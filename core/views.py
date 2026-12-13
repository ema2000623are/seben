"""Vues de l'espace cabinet et du portail client."""

import csv
import json
import uuid
from itertools import groupby
from pathlib import Path
from urllib.parse import quote

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from saas.models import PlatformSettings, Subscription

from .checklist import STATUS_META, get_item, items_for
from .deadlines import build_deadline_rows, deadline_summary, filter_deadlines
from .decorators import workspace_required
from .forms import (
    CabinetForm,
    ClientForm,
    DeadlineForm,
    LoginForm,
    NotesForm,
    ProfileForm,
    UploadForm,
)
from .models import AuditEntry, Client, CompliancePeriod, Document
from .periods import month_label, month_short, valid_period
from .services import (
    apply_status,
    build_overview,
    ensure_period,
    last_reminder_label,
    log_action,
    portal_url,
    register_status_change,
    reminder_message,
    statuses_for_clients,
    whatsapp_url,
)


class SebenLoginView(LoginView):
    template_name = "registration/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def get_success_url(self):
        if self.request.user.is_superuser:
            return reverse("platform_dashboard")
        return super().get_success_url()


def _client_or_404(request, pk):
    return get_object_or_404(Client.objects.select_related("cabinet"), pk=pk, cabinet=request.cabinet)


def _detail_url(client, period, anchor=None):
    url = reverse("client_detail", args=[client.pk]) + f"?periode={period}"
    if anchor:
        url += f"#{anchor}"
    return url


def _subscription(request):
    return getattr(request, "subscription", None)


@workspace_required
def dashboard(request):
    request.active_nav = "dashboard"
    period = request.period
    clients = list(Client.objects.filter(cabinet=request.cabinet, status="actif").order_by("name"))
    overviews = [build_overview(client, period) for client in clients]

    total_steps = sum(row["total"] for row in overviews)
    verified = sum(row["verified"] for row in overviews)
    received = sum(row["received"] for row in overviews)
    missing = sum(row["missing"] for row in overviews)
    ready = sum(1 for row in overviews if row["all_verified"])
    score = round(verified * 100 / total_steps) if total_steps else 0

    now = timezone.now()
    to_remind = 0
    for row in overviews:
        if not row["missing"]:
            continue
        last = row["last_reminder_at"]
        if last is None or (now - last).days >= 7:
            to_remind += 1

    priority = sorted(
        (row for row in overviews if not row["all_verified"]),
        key=lambda row: (-row["missing"], -row["received"], -row["total"]),
    )[:6]

    statuses = statuses_for_clients(clients, period)
    deadline_rows = build_deadline_rows(clients, period, request.cabinet, statuses)
    open_deadlines = [row for row in deadline_rows if row["state"] != "ok"][:5]
    deadline_counts = deadline_summary(deadline_rows)

    recent = (
        AuditEntry.objects.filter(cabinet=request.cabinet)
        .select_related("client", "actor")
        .order_by("-created_at")[:8]
    )
    regime_counts = {
        "reel": sum(1 for client in clients if client.regime == "reel"),
        "synthetique": sum(1 for client in clients if client.regime == "synthetique"),
    }

    context = {
        "clients": clients,
        "overviews": overviews,
        "priority": priority,
        "client_count": len(clients),
        "total_steps": total_steps,
        "verified": verified,
        "received": received,
        "missing": missing,
        "ready": ready,
        "score": score,
        "to_remind": to_remind,
        "open_deadlines": open_deadlines,
        "deadline_counts": deadline_counts,
        "recent": recent,
        "regime_counts": regime_counts,
        "subscription": _subscription(request),
    }
    return render(request, "dashboard.html", context)


@workspace_required
def clients_list(request):
    request.active_nav = "clients"
    query = request.GET.get("q", "").strip()
    regime = request.GET.get("regime", "")
    status_filter = request.GET.get("statut", "actif")

    base = Client.objects.filter(cabinet=request.cabinet)
    counts = {
        "actif": base.filter(status="actif").count(),
        "archive": base.filter(status="archive").count(),
        "tous": base.count(),
    }

    clients_qs = base
    if status_filter in ("actif", "archive"):
        clients_qs = clients_qs.filter(status=status_filter)
    if regime in ("reel", "synthetique"):
        clients_qs = clients_qs.filter(regime=regime)
    if query:
        clients_qs = clients_qs.filter(
            Q(name__icontains=query)
            | Q(short_name__icontains=query)
            | Q(contact_name__icontains=query)
            | Q(phone__icontains=query)
            | Q(nif__icontains=query)
        )
    clients_qs = clients_qs.order_by("name")

    paginator = Paginator(clients_qs, 24)
    page_obj = paginator.get_page(request.GET.get("page"))
    rows = [
        {"client": client, "overview": build_overview(client, request.period)}
        for client in page_obj.object_list
    ]

    context = {
        "page_obj": page_obj,
        "rows": rows,
        "counts": counts,
        "query": query,
        "regime": regime,
        "status_filter": status_filter,
        "period": request.period,
    }
    return render(request, "clients/list.html", context)


@workspace_required
def client_detail(request, pk):
    request.active_nav = "clients"
    client = _client_or_404(request, pk)
    period = request.period
    overview = build_overview(client, period)

    existing_periods = (
        CompliancePeriod.objects.filter(client=client)
        .exclude(period=period)
        .prefetch_related("items")
        .order_by("-period")[:6]
    )
    total_required = len(items_for(client.regime))
    history = []
    for period_obj in existing_periods:
        verified = sum(1 for item in period_obj.items.all() if item.status == "verified")
        received = sum(1 for item in period_obj.items.all() if item.status == "received")
        history.append(
            {
                "period": period_obj.period,
                "label": month_short(period_obj.period),
                "verified": verified,
                "received": received,
                "missing": max(total_required - verified - received, 0),
                "score": round(verified * 100 / total_required) if total_required else 0,
            }
        )

    audit = client.audit_entries.select_related("actor")[:10]
    context = {
        "client": client,
        "overview": overview,
        "history": history,
        "audit": audit,
        "notes_form": NotesForm(initial={"notes": overview["period_obj"].notes}),
        "portal_url": portal_url(request, client),
        "last_reminder": last_reminder_label(overview),
        "period": period,
    }
    return render(request, "clients/detail.html", context)


@workspace_required
def client_create(request):
    request.active_nav = "clients"
    subscription = _subscription(request)
    if subscription and not subscription.can_add_client():
        messages.warning(
            request,
            f"Votre plan {subscription.plan.name} autorise {subscription.max_clients} clients actifs. "
            "Contactez le super administrateur pour augmenter votre capacité.",
        )
        return redirect("billing")

    form = ClientForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        client = form.save(commit=False)
        client.cabinet = request.cabinet
        client.save()
        log_action(
            request.cabinet,
            request.user,
            "Client ajouté",
            f"{client.display_name} — {client.get_regime_display()}",
            client=client,
        )
        messages.success(request, f"Le client {client.display_name} est ajouté.")
        return redirect(_detail_url(client, request.period))

    return render(
        request,
        "clients/form.html",
        {"form": form, "mode": "create", "client": None},
    )


@workspace_required
def client_update(request, pk):
    request.active_nav = "clients"
    client = _client_or_404(request, pk)
    form = ClientForm(request.POST or None, instance=client)
    if request.method == "POST" and form.is_valid():
        form.save()
        log_action(
            request.cabinet,
            request.user,
            "Client modifié",
            f"{client.display_name} — fiche mise à jour",
            client=client,
        )
        messages.success(request, "La fiche client est mise à jour.")
        return redirect(_detail_url(client, request.period))

    return render(
        request,
        "clients/form.html",
        {"form": form, "mode": "edit", "client": client},
    )


@workspace_required
@require_POST
def client_toggle_status(request, pk):
    client = _client_or_404(request, pk)
    client.status = "archive" if client.status == "actif" else "actif"
    client.save(update_fields=["status", "updated_at"])
    action = "Client archivé" if client.status == "archive" else "Client réactivé"
    log_action(request.cabinet, request.user, action, client.display_name, client=client)
    messages.success(
        request,
        f"{client.display_name} est {'archivé' if client.status == 'archive' else 'réactivé'}.",
    )
    return redirect(_detail_url(client, request.period))


@workspace_required
@require_POST
def regenerate_portal(request, pk):
    client = _client_or_404(request, pk)
    client.access_token = uuid.uuid4()
    client.save(update_fields=["access_token", "updated_at"])
    log_action(
        request.cabinet,
        request.user,
        "Lien du portail régénéré",
        "L’ancien lien client ne fonctionne plus.",
        client=client,
    )
    messages.success(request, "Un nouveau lien de dépôt a été généré. L’ancien est invalidé.")
    return redirect(_detail_url(client, request.period))


@workspace_required
@require_POST
def item_status(request, pk, period, code):
    client = _client_or_404(request, pk)
    if not valid_period(period):
        messages.error(request, "Période invalide.")
        return redirect(_detail_url(client, request.period))
    item = get_item(code)
    if item is None or code not in {row.code for row in items_for(client.regime)}:
        messages.error(request, "Cette pièce n’est pas demandée pour ce client.")
        return redirect(_detail_url(client, period))

    status = request.POST.get("status")
    if status not in STATUS_META:
        messages.error(request, "Statut inconnu.")
        return redirect(_detail_url(client, period))

    period_obj, item = apply_status(client, period, code, status, actor=request.user)
    register_status_change(client, period_obj, item, status, request.user)
    messages.success(request, f"{item.label} : statut « {STATUS_META[status]['label']} » enregistré.")
    return redirect(_detail_url(client, period, anchor=f"item-{code}"))


@workspace_required
@require_POST
def save_notes(request, pk, period):
    client = _client_or_404(request, pk)
    if not valid_period(period):
        messages.error(request, "Période invalide.")
        return redirect(_detail_url(client, request.period))
    form = NotesForm(request.POST)
    if form.is_valid():
        period_obj = ensure_period(client, period, request.user)
        period_obj.notes = form.cleaned_data["notes"]
        period_obj.updated_at = timezone.now()
        period_obj.updated_by = request.user
        period_obj.save(update_fields=["notes", "updated_at", "updated_by"])
        log_action(
            request.cabinet,
            request.user,
            "Notes mises à jour",
            f"{client.display_name} — {month_label(period)}",
            client=client,
        )
        messages.success(request, "Les notes de période sont enregistrées.")
    else:
        messages.error(request, "Impossible d’enregistrer les notes.")
    return redirect(_detail_url(client, period, anchor="notes"))


@workspace_required
@require_POST
def upload_document(request, pk, period, code):
    client = _client_or_404(request, pk)
    if not valid_period(period):
        messages.error(request, "Période invalide.")
        return redirect(_detail_url(client, request.period))
    item = get_item(code)
    if item is None or code not in {row.code for row in items_for(client.regime)}:
        messages.error(request, "Cette pièce n’est pas demandée pour ce client.")
        return redirect(_detail_url(client, period))

    form = UploadForm(request.POST, request.FILES)
    if form.is_valid():
        uploaded = form.cleaned_data["file"]
        period_obj = ensure_period(client, period, request.user)
        document = Document(
            period=period_obj,
            item_code=code,
            file=uploaded,
            original_name=Path(uploaded.name).name[:240],
            content_type=getattr(uploaded, "content_type", "") or "application/octet-stream",
            size=uploaded.size,
            source="cabinet",
            uploaded_by=request.user,
        )
        document.save()
        apply_status(client, period, code, "received", actor=request.user)
        log_action(
            request.cabinet,
            request.user,
            "Document déposé",
            f"{client.display_name} — {item.label} — {document.original_name}",
            client=client,
        )
        messages.success(request, f"Le fichier « {document.original_name} » est déposé.")
    else:
        for field, errors in form.errors.items():
            for error in errors:
                messages.error(request, error)
    return redirect(_detail_url(client, period, anchor=f"item-{code}"))


@workspace_required
def document_download(request, pk):
    document = get_object_or_404(
        Document.objects.select_related("period__client"),
        pk=pk,
        period__client__cabinet=request.cabinet,
    )
    if not document.file:
        raise Http404("Fichier introuvable.")
    log_action(
        request.cabinet,
        request.user,
        "Document téléchargé",
        f"{document.client.display_name} — {document.original_name}",
        client=document.client,
    )
    try:
        response = FileResponse(
            document.file.open("rb"),
            as_attachment=True,
            filename=document.original_name,
            content_type=document.content_type or "application/octet-stream",
        )
        return response
    except FileNotFoundError as exc:
        raise Http404("Le fichier n’existe plus sur le disque.") from exc


@workspace_required
@require_POST
def document_delete(request, pk):
    document = get_object_or_404(
        Document.objects.select_related("period__client"),
        pk=pk,
        period__client__cabinet=request.cabinet,
    )
    client = document.client
    period = document.period.period
    code = document.item_code
    item = get_item(code)
    name = document.original_name
    document.file.delete(save=False)
    document.delete()
    log_action(
        request.cabinet,
        request.user,
        "Document supprimé",
        f"{client.display_name} — {item.label if item else code} — {name}",
        client=client,
    )
    messages.success(request, f"Le document « {name} » est supprimé.")
    return redirect(_detail_url(client, period, anchor=f"item-{code}"))


@workspace_required
def documents(request):
    request.active_nav = "documents"
    query = request.GET.get("q", "").strip()
    client_id = request.GET.get("client", "")
    period = request.GET.get("periode_doc", "")
    source = request.GET.get("source", "")

    document_qs = Document.objects.filter(
        period__client__cabinet=request.cabinet
    ).select_related("period__client", "uploaded_by")

    if query:
        document_qs = document_qs.filter(
            Q(original_name__icontains=query)
            | Q(period__client__name__icontains=query)
            | Q(period__client__short_name__icontains=query)
        )
    if client_id.isdigit():
        document_qs = document_qs.filter(period__client_id=int(client_id))
    if valid_period(period):
        document_qs = document_qs.filter(period__period=period)
    else:
        period = ""
    if source in ("cabinet", "client"):
        document_qs = document_qs.filter(source=source)

    total_size = document_qs.aggregate(total=Sum("size"))["total"] or 0
    paginator = Paginator(document_qs, 25)
    page_obj = paginator.get_page(request.GET.get("page"))

    periods = (
        CompliancePeriod.objects.filter(client__cabinet=request.cabinet)
        .values_list("period", flat=True)
        .distinct()
        .order_by("-period")
    )
    context = {
        "page_obj": page_obj,
        "query": query,
        "client_id": client_id,
        "period_filter": period,
        "source": source,
        "clients": Client.objects.filter(cabinet=request.cabinet).order_by("name"),
        "periods": periods,
        "total_size": total_size,
    }
    return render(request, "documents.html", context)


@workspace_required
def deadlines(request):
    request.active_nav = "deadlines"
    period = request.period
    horizon = request.GET.get("horizon", "open")
    code = request.GET.get("type", "")
    clients = list(Client.objects.filter(cabinet=request.cabinet, status="actif").order_by("name"))
    statuses = statuses_for_clients(clients, period)
    all_rows = build_deadline_rows(clients, period, request.cabinet, statuses)
    summary = deadline_summary(all_rows)
    rows = filter_deadlines(all_rows, horizon, code)

    groups = []
    for due, items in groupby(rows, key=lambda row: row["due"]):
        groups.append({"due": due, "rows": list(items)})

    context = {
        "groups": groups,
        "summary": summary,
        "horizon": horizon,
        "code": code,
        "count": len(rows),
        "total": len(all_rows),
        "period": period,
        "deadline_types": [
            ("tva", "TVA"),
            ("its", "ITS"),
            ("inps", "INPS"),
            ("dsf", "DSF"),
        ],
    }
    return render(request, "deadlines.html", context)


@workspace_required
def journal(request):
    request.active_nav = "journal"
    query = request.GET.get("q", "").strip()
    client_id = request.GET.get("client", "")
    entries = (
        AuditEntry.objects.filter(cabinet=request.cabinet)
        .select_related("client", "actor")
        .order_by("-created_at")
    )
    if query:
        entries = entries.filter(
            Q(action__icontains=query)
            | Q(detail__icontains=query)
            | Q(actor_name__icontains=query)
        )
    if client_id.isdigit():
        entries = entries.filter(client_id=int(client_id))
    paginator = Paginator(entries, 30)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "journal.html",
        {
            "page_obj": page_obj,
            "query": query,
            "client_id": client_id,
            "clients": Client.objects.filter(cabinet=request.cabinet).order_by("name"),
        },
    )


@login_required
def billing(request):
    if request.user.is_superuser:
        return redirect("platform_dashboard")
    request.active_nav = "billing"
    subscription = Subscription.objects.select_related("plan", "cabinet").filter(
        cabinet=request.cabinet
    ).first() if request.cabinet else None
    platform_settings = PlatformSettings.load()

    support_text = "Bonjour, je souhaite renouveler l’abonnement de mon cabinet sur Sèbèn."
    support_wa = None
    if platform_settings.wa_phone:
        support_wa = f"https://wa.me/{platform_settings.wa_phone}?text={quote(support_text)}"

    context = {
        "subscription": subscription,
        "subscription_state": subscription.effective_status if subscription else "missing",
        "platform_settings": platform_settings,
        "support_wa": support_wa,
        "payments": request.cabinet.payments.all()[:8] if request.cabinet else [],
        "blocked": subscription is None or not subscription.is_access_allowed,
    }
    return render(request, "billing.html", context)


@workspace_required
def settings_view(request):
    request.active_nav = "settings"
    cabinet = request.cabinet
    profile = request.profile
    cabinet_form = CabinetForm(instance=cabinet)
    deadline_form = DeadlineForm(instance=cabinet)
    profile_form = ProfileForm(
        initial={
            "first_name": request.user.first_name,
            "last_name": request.user.last_name,
            "email": request.user.email,
            "phone": profile.phone if profile else "",
            "role": profile.role if profile else "collaborateur",
        }
    )

    if request.method == "POST":
        section = request.POST.get("form")
        if section == "cabinet":
            cabinet_form = CabinetForm(request.POST, instance=cabinet)
            if cabinet_form.is_valid():
                cabinet_form.save()
                log_action(cabinet, request.user, "Paramètres modifiés", "Identité du cabinet")
                messages.success(request, "Les informations du cabinet sont enregistrées.")
                return redirect("settings")
        elif section == "deadlines":
            deadline_form = DeadlineForm(request.POST, instance=cabinet)
            if deadline_form.is_valid():
                deadline_form.save()
                log_action(cabinet, request.user, "Paramètres modifiés", "Jours d’échéance")
                messages.success(request, "Le calendrier des échéances est enregistré.")
                return redirect("settings")
        elif section == "profile":
            profile_form = ProfileForm(request.POST)
            if profile_form.is_valid():
                data = profile_form.cleaned_data
                request.user.first_name = data["first_name"]
                request.user.last_name = data["last_name"]
                request.user.email = data["email"]
                request.user.save()
                if profile:
                    profile.phone = data["phone"]
                    profile.role = data["role"]
                    profile.save()
                log_action(cabinet, request.user, "Profil modifié", "Coordonnées personnelles")
                messages.success(request, "Votre profil est mis à jour.")
                return redirect("settings")
        else:
            messages.error(request, "Formulaire inconnu.")

    context = {
        "cabinet_form": cabinet_form,
        "deadline_form": deadline_form,
        "profile_form": profile_form,
        "team": cabinet.members.select_related("user"),
        "subscription": _subscription(request),
        "client_count": cabinet.clients.count(),
        "document_count": Document.objects.filter(period__client__cabinet=cabinet).count(),
    }
    return render(request, "settings.html", context)


def _csv_cell(value):
    text = "" if value is None else str(value)
    if text.startswith(("=", "+", "-", "@")):
        text = "'" + text
    return text


@workspace_required
def export_clients_csv(request):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    filename = f"seben-clients-{request.period}.csv"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response.write("\ufeff")
    writer = csv.writer(response, delimiter=";")
    writer.writerow(
        [
            "Client", "Régime", "Secteur", "NIF", "RCCM", "Contact",
            "Téléphone", "Salariés", "Pièces vérifiées", "Pièces reçues",
            "Pièces manquantes", "Progression", "Statut",
        ]
    )
    clients = Client.objects.filter(cabinet=request.cabinet).order_by("name")
    for client in clients:
        overview = build_overview(client, request.period)
        writer.writerow(
            [
                _csv_cell(client.name),
                _csv_cell(client.get_regime_display()),
                _csv_cell(client.sector),
                _csv_cell(client.nif),
                _csv_cell(client.rccm),
                _csv_cell(client.contact_name),
                _csv_cell(client.phone),
                client.employees,
                overview["verified"],
                overview["received"],
                overview["missing"],
                f"{overview['score']} %",
                _csv_cell(client.get_status_display()),
            ]
        )
    log_action(
        request.cabinet,
        request.user,
        "Export CSV",
        f"Clients — période {month_label(request.period)}",
    )
    return response


def _iso(value):
    return value.isoformat() if value is not None else None


@workspace_required
def export_backup(request):
    cabinet = request.cabinet
    clients = []
    for client in cabinet.clients.all():
        periods = []
        for period_obj in client.periods.all():
            periods.append(
                {
                    "period": period_obj.period,
                    "notes": period_obj.notes,
                    "last_reminder_at": _iso(period_obj.last_reminder_at),
                    "items": [
                        {
                            "code": item.item_code,
                            "status": item.status,
                            "updated_at": _iso(item.updated_at),
                        }
                        for item in period_obj.items.all()
                    ],
                    "documents": [
                        {
                            "item_code": document.item_code,
                            "name": document.original_name,
                            "size": document.size,
                            "source": document.source,
                            "uploaded_at": _iso(document.uploaded_at),
                            "path": document.file.name if document.file else "",
                        }
                        for document in period_obj.documents.all()
                    ],
                }
            )
        clients.append(
            {
                "name": client.name,
                "short_name": client.short_name,
                "legal_form": client.legal_form,
                "regime": client.regime,
                "sector": client.sector,
                "nif": client.nif,
                "rccm": client.rccm,
                "contact_name": client.contact_name,
                "phone": client.phone,
                "email": client.email,
                "address": client.address,
                "employees": client.employees,
                "status": client.status,
                "periods": periods,
            }
        )

    payload = {
        "application": "Sèbèn",
        "version": 1,
        "generated_at": timezone.now().isoformat(),
        "cabinet": {
            "name": cabinet.name,
            "city": cabinet.city,
            "phone": cabinet.phone,
            "email": cabinet.email,
            "address": cabinet.address,
        },
        "clients": clients,
        "audit": [
            {
                "at": entry.created_at.isoformat(),
                "actor": entry.actor_name,
                "action": entry.action,
                "detail": entry.detail,
                "client": entry.client.name if entry.client else "",
            }
            for entry in cabinet.audit_entries.select_related("client")[:1000]
        ],
        "note": "Les fichiers binaires ne sont pas inclus dans cette sauvegarde JSON. Sauvegardez aussi le dossier media/.",
    }
    response = HttpResponse(
        json.dumps(payload, ensure_ascii=False, indent=2),
        content_type="application/json; charset=utf-8",
    )
    response["Content-Disposition"] = 'attachment; filename="seben-sauvegarde.json"'
    return response


@workspace_required
def reminder(request, pk):
    request.active_nav = "clients"
    client = _client_or_404(request, pk)
    period = request.period
    overview = build_overview(client, period)
    absolute_portal = portal_url(request, client)
    message = reminder_message(client, overview, request.cabinet, absolute_portal)
    wa_url = whatsapp_url(client, message)
    context = {
        "client": client,
        "overview": overview,
        "message": message,
        "wa_url": wa_url,
        "portal_url": absolute_portal,
        "last_reminder": last_reminder_label(overview),
        "period": period,
    }
    return render(request, "reminder.html", context)


@workspace_required
@require_POST
def reminder_sent(request, pk):
    client = _client_or_404(request, pk)
    period = request.POST.get("period", request.period)
    if not valid_period(period):
        period = request.period
    period_obj = ensure_period(client, period, request.user)
    period_obj.last_reminder_at = timezone.now()
    period_obj.save(update_fields=["last_reminder_at"])
    missing = build_overview(client, period)["missing"]
    log_action(
        request.cabinet,
        request.user,
        "Relance WhatsApp",
        f"{client.display_name} — {missing} pièce(s) manquante(s) — {month_label(period)}",
        client=client,
    )
    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse({"ok": True, "label": last_reminder_label(build_overview(client, period))})
    messages.success(request, "La relance est enregistrée dans le journal.")
    return redirect(reverse("reminder", args=[client.pk]) + f"?periode={period}&envoye=1")


def portal(request, token):
    client = get_object_or_404(
        Client.objects.select_related("cabinet"),
        access_token=token,
        portal_enabled=True,
    )
    subscription = Subscription.objects.select_related("plan").filter(cabinet=client.cabinet).first()
    if subscription is None or not subscription.is_access_allowed:
        return render(
            request,
            "portal_blocked.html",
            {
                "client": client,
                "platform_settings": PlatformSettings.load(),
            },
            status=403,
        )

    requested_period = request.GET.get("periode") or request.POST.get("period")
    period = requested_period if valid_period(requested_period) else timezone.localdate().strftime("%Y-%m")
    overview = build_overview(client, period)

    if request.method == "POST":
        code = request.POST.get("item_code", "")
        item = get_item(code)
        if item is None or code not in {row.code for row in items_for(client.regime)}:
            messages.error(request, "Cette pièce n’est pas demandée.")
        else:
            form = UploadForm(request.POST, request.FILES)
            if form.is_valid():
                uploaded = form.cleaned_data["file"]
                period_obj = ensure_period(client, period)
                document = Document(
                    period=period_obj,
                    item_code=code,
                    file=uploaded,
                    original_name=Path(uploaded.name).name[:240],
                    content_type=getattr(uploaded, "content_type", "") or "application/octet-stream",
                    size=uploaded.size,
                    source="client",
                )
                document.save()
                apply_status(client, period, code, "received")
                log_action(
                    client.cabinet,
                    None,
                    "Document déposé",
                    f"{client.display_name} — {item.label} — {document.original_name} (portail client)",
                    client=client,
                    actor_name="Client (portail)",
                )
                messages.success(request, f"Merci, le fichier « {document.original_name} » a bien été reçu.")
                return redirect(
                    reverse("portal", args=[client.access_token])
                    + f"?periode={period}&envoye=1#item-{code}"
                )
            for errors in form.errors.values():
                for error in errors:
                    messages.error(request, error)

    response = render(
        request,
        "portal.html",
        {
            "client": client,
            "overview": overview,
            "period": period,
            "platform_settings": PlatformSettings.load(),
        },
    )
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response
