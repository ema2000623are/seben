"""
Calendrier indicatif des obligations fiscales et sociales.

Les dates sont calculées à partir des paramètres du cabinet. Elles ne
remplacent pas les textes officiels : la DGI et l'INPS restent la référence.
"""

from datetime import date

from .checklist import DEADLINE_TYPES
from .periods import next_month, parse_period, safe_date, today


def obligations_for_client(client, period: str, cabinet) -> list[dict]:
    """Obligations rattachées à un mois d'activité pour un client."""
    year, month = parse_period(period)
    next_year, next_month_number = next_month(period)
    rows: list[dict] = []

    if client.regime == "reel":
        rows.append(
            _row(
                "tva",
                safe_date(next_year, next_month_number, cabinet.tva_day),
                "Déclaration et paiement de la TVA (18 %)",
                "Mensuelle",
            )
        )

    if client.employees > 0:
        rows.append(
            _row(
                "its",
                safe_date(next_year, next_month_number, cabinet.its_day),
                "Impôt sur les traitements et salaires",
                "Mensuelle",
            )
        )

        if client.employees > 9:
            rows.append(
                _row(
                    "inps",
                    safe_date(next_year, next_month_number, cabinet.inps_day),
                    "Cotisations sociales INPS",
                    "Mensuelle (10 salariés et plus)",
                )
            )
        elif month % 3 == 0:
            rows.append(
                _row(
                    "inps",
                    safe_date(next_year, next_month_number, cabinet.inps_day),
                    "Cotisations sociales INPS",
                    "Trimestrielle (moins de 10 salariés)",
                )
            )

    if client.regime == "reel":
        rows.append(
            _row(
                "dsf",
                safe_date(year + 1, cabinet.dsf_month, cabinet.dsf_day),
                "Déclaration statistique et fiscale annuelle",
                "Annuelle",
            )
        )

    return rows


def _row(code: str, due: date, description: str, frequency: str) -> dict:
    meta = DEADLINE_TYPES[code]
    return {
        "code": code,
        "label": meta["label"],
        "icon": meta["icon"],
        "item_code": meta["item_code"],
        "due": due,
        "description": description,
        "frequency": frequency,
    }


def build_deadline_rows(clients, period: str, cabinet, statuses: dict) -> list[dict]:
    """Fusionne obligations, statuts de pièces et jours restants."""
    reference = today()
    rows = []
    for client in clients:
        for obligation in obligations_for_client(client, period, cabinet):
            item_status = statuses.get((client.pk, obligation["item_code"]), "missing")
            due = obligation["due"]
            days = (due - reference).days
            if item_status == "verified":
                state = "ok"
            elif days < 0:
                state = "late"
            elif item_status == "received":
                state = "review"
            else:
                state = "waiting"

            if days < 0:
                timing = f"En retard de {abs(days)} j"
            elif days == 0:
                timing = "Aujourd’hui"
            elif days == 1:
                timing = "Demain"
            else:
                timing = f"Dans {days} j"

            rows.append(
                {
                    **obligation,
                    "client": client,
                    "item_status": item_status,
                    "state": state,
                    "days": days,
                    "timing": timing,
                }
            )
    rows.sort(key=lambda row: (row["due"], row["client"].name, row["label"]))
    return rows


def deadline_summary(rows) -> dict:
    reference = today()
    return {
        "late": sum(1 for row in rows if row["state"] == "late"),
        "week": sum(1 for row in rows if row["state"] != "ok" and 0 <= (row["due"] - reference).days <= 7),
        "waiting": sum(1 for row in rows if row["state"] in ("waiting", "review")),
        "ok": sum(1 for row in rows if row["state"] == "ok"),
    }


def filter_deadlines(rows, horizon: str, code: str) -> list[dict]:
    reference = today()
    filtered = rows
    if code:
        filtered = [row for row in filtered if row["code"] == code]
    if horizon == "late":
        filtered = [row for row in filtered if row["state"] == "late"]
    elif horizon == "week":
        filtered = [row for row in filtered if 0 <= (row["due"] - reference).days <= 7 and row["state"] != "ok"]
    elif horizon == "month":
        filtered = [row for row in filtered if 0 <= (row["due"] - reference).days <= 31 and row["state"] != "ok"]
    elif horizon == "open":
        filtered = [row for row in filtered if row["state"] != "ok"]
    return filtered
