"""
Services SaaS : dates d'abonnement, encaissements, création d'un tenant.
"""

import secrets
import string
from calendar import monthrange
from datetime import date, timedelta

from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone

from core.models import Cabinet, UserProfile
from core.services import log_action

from .models import Payment, Subscription

PASSWORD_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789"


def add_months_date(value: date, months: int) -> date:
    index = value.month - 1 + months
    year = value.year + index // 12
    month = index % 12 + 1
    day = min(value.day, monthrange(year, month)[1])
    return date(year, month, day)


def generate_password(length: int = 12) -> str:
    return "".join(secrets.choice(PASSWORD_ALPHABET) for _ in range(length))


def start_subscription(cabinet, plan, *, months=1, trial=False, trial_days=14, actor=None):
    today = timezone.localdate()
    if trial:
        ends_on = today + timedelta(days=max(trial_days, 1)) - timedelta(days=1)
        status = "trial"
    else:
        ends_on = add_months_date(today, max(months, 1)) - timedelta(days=1)
        status = "active"
    subscription = Subscription.objects.create(
        cabinet=cabinet,
        plan=plan,
        status=status,
        starts_on=today,
        ends_on=ends_on,
    )
    log_action(
        cabinet,
        actor,
        "Abonnement créé",
        f"{plan.name} — {status} — fin le {ends_on:%d/%m/%Y}",
        client=None,
    )
    return subscription


def extend_subscription(
    subscription,
    *,
    months=0,
    plan=None,
    status=None,
    actor=None,
    amount=0,
    method="orange_money",
    reference="",
    note="",
    paid_on=None,
):
    """Prolonge, change de plan, change de statut et encaisse si besoin."""
    today = timezone.localdate()
    old_plan = subscription.plan
    if plan is not None:
        subscription.plan = plan

    if months and months > 0:
        if subscription.ends_on >= today:
            base = subscription.ends_on + timedelta(days=1)
        else:
            base = today
        subscription.ends_on = add_months_date(base, months) - timedelta(days=1)

    if status is not None:
        subscription.status = status
    elif months and months > 0 and subscription.status in ("suspended", "cancelled"):
        subscription.status = "active"

    subscription.save()

    detail_parts = []
    if plan is not None and plan != old_plan:
        detail_parts.append(f"plan {old_plan.name} → {plan.name}")
    if months:
        detail_parts.append(f"+{months} mois")
    detail_parts.append(f"fin le {subscription.ends_on:%d/%m/%Y}")
    log_action(
        subscription.cabinet,
        actor,
        "Abonnement modifié",
        " — ".join(detail_parts),
    )

    payment = None
    if amount and amount > 0:
        payment = record_payment(
            subscription.cabinet,
            amount=amount,
            method=method,
            reference=reference,
            note=note,
            actor=actor,
            subscription=subscription,
            paid_on=paid_on,
        )
    return payment


def record_payment(
    cabinet,
    *,
    amount,
    method="orange_money",
    reference="",
    note="",
    actor=None,
    subscription=None,
    paid_on=None,
):
    payment = Payment.objects.create(
        cabinet=cabinet,
        subscription=subscription,
        amount_fcfa=amount,
        method=method,
        reference=reference,
        note=note,
        paid_on=paid_on or timezone.localdate(),
        period_start=subscription.starts_on if subscription else None,
        period_end=subscription.ends_on if subscription else None,
        recorded_by=actor,
    )
    log_action(
        cabinet,
        actor,
        "Paiement encaissé",
        f"{amount} FCFA — {payment.get_method_display()} — {reference or 'sans référence'}",
    )
    return payment


@transaction.atomic
def create_tenant(
    *,
    cabinet_data,
    owner_data,
    plan,
    months=1,
    trial=False,
    trial_days=14,
    actor=None,
):
    """Crée le cabinet, le compte propriétaire et l'abonnement."""
    cabinet = Cabinet.objects.create(**cabinet_data)
    password = generate_password()
    user = User.objects.create_user(
        username=owner_data["username"],
        email=owner_data.get("email", ""),
        password=password,
        first_name=owner_data.get("first_name", ""),
        last_name=owner_data.get("last_name", ""),
    )
    UserProfile.objects.get_or_create(user=user)
    profile = user.profile
    profile.cabinet = cabinet
    profile.role = "associe"
    profile.phone = owner_data.get("phone", "")
    profile.save()
    subscription = start_subscription(
        cabinet,
        plan,
        months=months,
        trial=trial,
        trial_days=trial_days,
        actor=actor,
    )
    log_action(
        cabinet,
        actor,
        "Espace entreprise créé",
        f"Propriétaire : {user.get_full_name() or user.username}",
    )
    return cabinet, user, password, subscription


def reset_owner_password(user, *, actor=None):
    password = generate_password()
    user.set_password(password)
    user.save(update_fields=["password"])
    profile = getattr(user, "profile", None)
    if profile and profile.cabinet_id:
        log_action(
            profile.cabinet,
            actor,
            "Mot de passe réinitialisé",
            f"Compte {user.username}",
        )
    return password


def next_renewal_estimate(subscription_date: date, months: int) -> date:
    return add_months_date(subscription_date, max(months, 1)) - timedelta(days=1)
