"""
Services métier de Sèbèn.

Ce fichier concentre la logique qui n'appartient ni aux modèles ni aux vues :
création paresseuse d'une période, calcul de progression, journal d'audit,
message de relance WhatsApp.
"""

from collections import defaultdict
from urllib.parse import quote

from django.urls import reverse
from django.utils import timezone

from .checklist import STATUS_META, get_item, items_for
from .models import AuditEntry, CompliancePeriod, Document, ItemStatus
from .periods import month_label, valid_period


def ensure_period(client, period: str, actor=None) -> CompliancePeriod:
    """Crée la période et les statuts manquants, sans écraser l'existant."""
    if not valid_period(period):
        raise ValueError(f"Période invalide : {period!r}")

    period_obj, _ = CompliancePeriod.objects.get_or_create(
        client=client,
        period=period,
    )
    existing = set(period_obj.items.values_list("item_code", flat=True))
    missing = [
        ItemStatus(period=period_obj, item_code=item.code, status="missing", updated_by=actor)
        for item in items_for(client.regime)
        if item.code not in existing
    ]
    if missing:
        ItemStatus.objects.bulk_create(missing)
    return period_obj


def build_overview(client, period: str) -> dict:
    """Photo complète d'un client pour une période."""
    period_obj = ensure_period(client, period)
    statuses = {item.item_code: item for item in period_obj.items.all()}
    documents = defaultdict(list)
    for document in period_obj.documents.all():
        documents[document.item_code].append(document)

    rows = []
    verified = received = missing = 0
    for checklist_item in items_for(client.regime):
        status_obj = statuses.get(checklist_item.code)
        status = status_obj.status if status_obj else "missing"
        if status == "verified":
            verified += 1
        elif status == "received":
            received += 1
        else:
            missing += 1
        item_documents = documents.get(checklist_item.code, [])
        rows.append(
            {
                "item": checklist_item,
                "status": status,
                "status_label": STATUS_META[status]["label"],
                "status_obj": status_obj,
                "documents": item_documents,
                "latest_document": item_documents[0] if item_documents else None,
                "document_count": len(item_documents),
            }
        )

    total = len(rows) or 1
    return {
        "client": client,
        "period": period,
        "period_label": month_label(period),
        "period_obj": period_obj,
        "items": rows,
        "total": len(rows),
        "verified": verified,
        "received": received,
        "missing": missing,
        "score": round(verified * 100 / total),
        "verified_pct": round(verified * 100 / total),
        "received_pct": round(received * 100 / total),
        "complete": missing == 0,
        "all_verified": verified == len(rows) and verified > 0,
        "documents_count": sum(len(row["documents"]) for row in rows),
        "last_reminder_at": period_obj.last_reminder_at,
    }


def statuses_for_clients(clients, period: str) -> dict:
    """Statuts de toutes les pièces d'un lot de clients, en une requête."""
    rows = ItemStatus.objects.filter(
        period__period=period,
        period__client__in=clients,
    ).values_list("period__client_id", "item_code", "status")
    return {(client_id, code): status for client_id, code, status in rows}


def log_action(cabinet, actor, action, detail="", client=None, actor_name=None):
    """Écrit une entrée d'audit, même si l'acteur est anonyme."""
    if actor_name:
        name = actor_name
    elif actor is not None and getattr(actor, "is_authenticated", False):
        name = actor.get_full_name() or actor.username
    elif actor is not None:
        name = str(actor)
    else:
        name = "Système"
    return AuditEntry.objects.create(
        cabinet=cabinet,
        client=client,
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        actor_name=name,
        action=action,
        detail=detail,
    )


def client_documents(client, period: str):
    return Document.objects.filter(
        period__client=client,
        period__period=period,
    ).select_related("period", "uploaded_by")


def portal_url(request, client) -> str:
    return request.build_absolute_uri(reverse("portal", args=[client.access_token]))


def _plural(count: int, singular: str, plural: str) -> str:
    return singular if count == 1 else plural


def reminder_message(client, overview, cabinet, absolute_portal_url: str) -> str:
    """Message WhatsApp pré-rempli, court et lisible sur un petit écran."""
    missing = [row["item"].label for row in overview["items"] if row["status"] == "missing"]
    received = [row["item"].label for row in overview["items"] if row["status"] == "received"]
    contact = client.contact_name or client.display_name
    intro = (
        f"{cabinet.name} prépare le dossier de {overview['period_label']} "
        if cabinet.name.lower().startswith("cabinet")
        else f"Le cabinet {cabinet.name} prépare le dossier de {overview['period_label']} "
    )

    lines = [
        f"Bonjour {contact},",
        "",
        f"{intro}pour {client.display_name}.",
    ]
    if missing:
        lines.append(
            f"Il manque {len(missing)} {_plural(len(missing), 'pièce', 'pièces')} :"
        )
        lines.extend(f"• {label}" for label in missing)
    else:
        lines.append("Toutes les pièces demandées ont bien été reçues. Merci.")
    if received:
        lines.append("")
        lines.append(
            f"{len(received)} {_plural(len(received), 'pièce', 'pièces')} "
            f"{_plural(len(received), 'déjà reçue', 'déjà reçues')}, "
            "en cours de vérification."
        )
    if missing:
        lines.extend(
            [
                "",
                "Vous pouvez les déposer directement ici, sans compte :",
                absolute_portal_url,
            ]
        )
    lines.extend(["", "Merci pour votre réactivité.", cabinet.name])
    if cabinet.phone:
        lines.append(cabinet.phone)
    return "\n".join(lines)


def whatsapp_url(client, message: str) -> str | None:
    if not client.wa_phone:
        return None
    return f"https://wa.me/{client.wa_phone}?text={quote(message)}"


def last_reminder_label(overview) -> str:
    value = overview.get("last_reminder_at")
    if not value:
        return "Aucune relance enregistrée"
    return f"Dernière relance : {timezone.localtime(value):%d/%m/%Y à %H:%M}"


def apply_status(client, period: str, item_code: str, status: str, actor=None):
    """Met à jour une pièce et journalise l'action. Retourne (période, libellé)."""
    item = get_item(item_code)
    if item is None or item.code not in {row.code for row in items_for(client.regime)}:
        raise ValueError("Pièce inconnue pour ce régime fiscal.")
    if status not in STATUS_META:
        raise ValueError("Statut inconnu.")

    period_obj = ensure_period(client, period, actor)
    status_obj, _ = ItemStatus.objects.get_or_create(
        period=period_obj,
        item_code=item_code,
        defaults={"status": status},
    )
    status_obj.status = status
    status_obj.updated_at = timezone.now()
    status_obj.updated_by = actor if getattr(actor, "is_authenticated", False) else None
    status_obj.save(update_fields=["status", "updated_at", "updated_by"])
    period_obj.updated_at = timezone.now()
    period_obj.updated_by = status_obj.updated_by
    period_obj.save(update_fields=["updated_at", "updated_by"])
    return period_obj, item


ACTION_BY_STATUS = {
    "missing": "Pièce marquée manquante",
    "received": "Pièce reçue",
    "verified": "Pièce vérifiée",
}


def register_status_change(client, period_obj, item, status, actor):
    action = ACTION_BY_STATUS[status]
    log_action(
        client.cabinet,
        actor,
        action,
        f"{client.display_name} — {item.label}",
        client=client,
    )
    if status == "verified":
        overview = build_overview(client, period_obj.period)
        if overview["all_verified"]:
            log_action(
                client.cabinet,
                actor,
                "Dossier validé",
                f"{client.display_name} — {month_label(period_obj.period)}",
                client=client,
            )
    return action
