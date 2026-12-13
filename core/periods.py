"""
Petites fonctions de manipulation des périodes mensuelles.

Une période est toujours une chaîne « AAAA-MM » : 2026-12.
Aucune dépendance à la base de données.
"""

from calendar import monthrange
from datetime import date

from django.utils import timezone

MONTH_NAMES = (
    "janvier",
    "février",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "août",
    "septembre",
    "octobre",
    "novembre",
    "décembre",
)

MONTH_SHORT = (
    "janv.",
    "févr.",
    "mars",
    "avr.",
    "mai",
    "juin",
    "juil.",
    "août",
    "sept.",
    "oct.",
    "nov.",
    "déc.",
)


def current_period() -> str:
    """Mois courant au fuseau du cabinet (Africa/Bamako)."""
    today = timezone.localdate()
    return f"{today.year:04d}-{today.month:02d}"


def today() -> date:
    return timezone.localdate()


def valid_period(value: str | None) -> bool:
    """Vrai si la valeur ressemble à une période réelle."""
    if not value or not isinstance(value, str):
        return False
    parts = value.split("-")
    if len(parts) != 2 or len(parts[0]) != 4 or len(parts[1]) != 2:
        return False
    if not (parts[0].isdigit() and parts[1].isdigit()):
        return False
    month = int(parts[1])
    return 1 <= month <= 12


def parse_period(period: str) -> tuple[int, int]:
    if not valid_period(period):
        raise ValueError(f"Période invalide : {period!r}")
    year, month = period.split("-")
    return int(year), int(month)


def add_months(period: str, delta: int) -> str:
    year, month = parse_period(period)
    index = year * 12 + (month - 1) + delta
    new_year, new_month = divmod(index, 12)
    return f"{new_year:04d}-{new_month + 1:02d}"


def next_month(period: str) -> tuple[int, int]:
    return parse_period(add_months(period, 1))


def month_label(period: str) -> str:
    year, month = parse_period(period)
    return f"{MONTH_NAMES[month - 1].capitalize()} {year}"


def month_short(period: str) -> str:
    year, month = parse_period(period)
    return f"{MONTH_SHORT[month - 1]} {year}"


def period_code(period: str) -> str:
    return period.replace("-", "")


def safe_date(year: int, month: int, day: int) -> date:
    """Ramène un jour hors limites au dernier jour du mois."""
    return date(year, month, min(max(day, 1), monthrange(year, month)[1]))


def period_choices(selected: str, back: int = 18, forward: int = 3) -> list[dict]:
    """Choix du sélecteur de période, du plus récent au plus ancien."""
    center = current_period()
    values = [add_months(center, delta) for delta in range(forward, -back - 1, -1)]
    if selected not in values:
        values.append(selected)
        values = sorted(set(values), reverse=True)
    return [{"value": value, "label": month_label(value)} for value in values]


def previous_periods(period: str, count: int) -> list[str]:
    return [add_months(period, -offset) for offset in range(1, count + 1)]
