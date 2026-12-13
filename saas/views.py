"""
Console super admin de la plateforme Sèbèn.

Elle gère les entreprises clientes (tenants), leurs abonnements, les
paiements et les plans commerciaux. Elle est réservée aux superusers.
"""

from datetime import date

from django.contrib import messages
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.models import AuditEntry, Cabinet, Document
from core.services import log_action

from .decorators import platform_admin_required
from .forms import (
    PaymentForm,
    PlanForm,
    PlatformSettingsForm,
    SubscriptionActionForm,
    TenantCreateForm,
    TenantEditForm,
)
from .models import Payment, Plan, PlatformSettings, Subscription
from .services import (
    create_tenant,
    extend_subscription,
    record_payment,
    reset_owner_password,
)


def _owner_profile(cabinet):
    # Le propriétaire est le premier compte associé créé pour ce cabinet.
    members = cabinet.members.select_related("user").order_by("user__date_joined", "user__pk")
    return members.filter(role="associe").first() or members.first()


def _store_credentials(request, cabinet, username, password, label="Compte propriétaire"):
    store = request.session.get("tenant_credentials", {})
    store[str(cabinet.pk)] = {
        "username": username,
        "password": password,
        "label": label,
    }
    request.session["tenant_credentials"] = store


def _pop_credentials(request, cabinet):
    store = request.session.get("tenant_credentials", {})
    credentials = store.pop(str(cabinet.pk), None)
    request.session["tenant_credentials"] = store
    return credentials


def _rows_with_state(subscriptions):
    rows = []
    for subscription in subscriptions:
        rows.append(
            {
                "subscription": subscription,
                "cabinet": subscription.cabinet,
                "state": subscription.effective_status,
                "days_left": subscription.days_left,
            }
        )
    return rows


@platform_admin_required
def dashboard(request):
    today = timezone.localdate()
    subscriptions = list(
        Subscription.objects.select_related("cabinet", "plan").order_by("ends_on")
    )
    rows = _rows_with_state(subscriptions)
    allowed = [row for row in rows if row["state"] in ("active", "trial")]
    active_paying = [row for row in allowed if row["state"] == "active"]
    mrr = sum(row["subscription"].plan.price_fcfa for row in active_paying)
    expiring = [row for row in allowed if 0 <= row["days_left"] <= 7]
    attention = [
        row for row in rows if row["state"] in ("expired", "suspended", "cancelled", "missing")
    ]

    revenue_month = (
        Payment.objects.filter(
            paid_on__year=today.year,
            paid_on__month=today.month,
        ).aggregate(total=Sum("amount_fcfa"))["total"]
        or 0
    )
    recent_payments = Payment.objects.select_related("cabinet", "subscription__plan")[:6]
    recent_activity = AuditEntry.objects.select_related("cabinet", "client").order_by("-created_at")[:10]

    plan_counts = {}
    for row in allowed:
        name = row["subscription"].plan.name
        plan_counts[name] = plan_counts.get(name, 0) + 1

    context = {
        "active_nav": "platform_dashboard",
        "rows": rows[:8],
        "tenant_count": len(rows),
        "active_count": len(allowed),
        "trial_count": sum(1 for row in allowed if row["state"] == "trial"),
        "attention_count": len(attention),
        "expiring": expiring[:6],
        "attention": attention[:6],
        "mrr": mrr,
        "revenue_month": revenue_month,
        "recent_payments": recent_payments,
        "recent_activity": recent_activity,
        "plan_counts": sorted(plan_counts.items(), key=lambda item: -item[1]),
        "total_clients": Cabinet.objects.aggregate(total=Count("clients"))["total"] or 0,
        "today": today,
    }
    return render(request, "saas/dashboard.html", context)


@platform_admin_required
def tenants(request):
    query = request.GET.get("q", "").strip()
    state_filter = request.GET.get("etat", "")
    plan_filter = request.GET.get("plan", "")

    cabinets = (
        Cabinet.objects.select_related("subscription__plan")
        .annotate(
            member_count=Count("members", distinct=True),
            client_count=Count("clients", distinct=True),
        )
        .order_by("name")
    )
    if query:
        cabinets = cabinets.filter(
            Q(name__icontains=query)
            | Q(email__icontains=query)
            | Q(phone__icontains=query)
            | Q(city__icontains=query)
        )
    if plan_filter:
        cabinets = cabinets.filter(subscription__plan_id=plan_filter)

    cabinet_list = list(cabinets)
    rows = []
    for cabinet in cabinet_list:
        subscription = getattr(cabinet, "subscription", None)
        state = subscription.effective_status if subscription else "missing"
        if state_filter and state != state_filter:
            continue
        rows.append(
            {
                "cabinet": cabinet,
                "subscription": subscription,
                "state": state,
                "days_left": subscription.days_left if subscription else None,
            }
        )

    paginator = Paginator(rows, 20)
    page_obj = paginator.get_page(request.GET.get("page"))
    context = {
        "active_nav": "platform_tenants",
        "page_obj": page_obj,
        "total": len(rows),
        "query": query,
        "state_filter": state_filter,
        "plan_filter": plan_filter,
        "plans": Plan.objects.all(),
        "states": [
            ("active", "Actif"),
            ("trial", "Essai"),
            ("expired", "Expiré"),
            ("suspended", "Suspendu"),
            ("cancelled", "Résilié"),
            ("missing", "Sans abonnement"),
        ],
    }
    return render(request, "saas/tenants.html", context)


@platform_admin_required
def tenant_create(request):
    plans = Plan.objects.filter(is_active=True)
    if not plans.exists():
        messages.warning(request, "Créez d’abord un plan commercial avant d’ouvrir une entreprise.")
        return redirect("platform_plans")

    form = TenantCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        platform_settings = PlatformSettings.load()
        cabinet, user, password, subscription = create_tenant(
            cabinet_data=form.cabinet_data(),
            owner_data=form.owner_data(),
            plan=form.cleaned_data["plan"],
            months=int(form.cleaned_data["duration_months"]),
            trial=form.cleaned_data["start_with_trial"],
            trial_days=platform_settings.trial_days,
            actor=request.user,
        )
        _store_credentials(request, cabinet, user.username, password)
        messages.success(
            request,
            f"L’espace {cabinet.name} est créé. Le mot de passe du propriétaire est affiché ci-dessous : "
            "communiquez-le de façon sécurisée.",
        )
        return redirect("platform_tenant_detail", pk=cabinet.pk)

    return render(
        request,
        "saas/tenant_form.html",
        {
            "active_nav": "platform_tenants",
            "form": form,
            "mode": "create",
            "trial_days": PlatformSettings.load().trial_days,
        },
    )


@platform_admin_required
def tenant_detail(request, pk):
    cabinet = get_object_or_404(
        Cabinet.objects.select_related("subscription__plan"),
        pk=pk,
    )
    subscription = getattr(cabinet, "subscription", None)
    owner_profile = _owner_profile(cabinet)
    owner = owner_profile.user if owner_profile else None

    client_qs = cabinet.clients.all()
    document_qs = Document.objects.filter(period__client__cabinet=cabinet)
    storage = document_qs.aggregate(total=Sum("size"))["total"] or 0
    payments = cabinet.payments.select_related("subscription__plan")[:10]
    audit = cabinet.audit_entries.select_related("client")[:10]

    credentials = _pop_credentials(request, cabinet)

    context = {
        "active_nav": "platform_tenants",
        "cabinet": cabinet,
        "subscription": subscription,
        "state": subscription.effective_status if subscription else "missing",
        "days_left": subscription.days_left if subscription else None,
        "owner": owner,
        "owner_profile": owner_profile,
        "members": cabinet.members.select_related("user"),
        "client_count": client_qs.filter(status="actif").count(),
        "archived_count": client_qs.filter(status="archive").count(),
        "document_count": document_qs.count(),
        "storage": storage,
        "payments": payments,
        "audit": audit,
        "credentials": credentials,
        "max_clients": subscription.plan.max_clients if subscription else None,
        "max_users": subscription.plan.max_users if subscription else None,
        "clients_pct": subscription.clients_usage_pct() if subscription else 0,
        "users_pct": subscription.users_usage_pct() if subscription else 0,
    }
    return render(request, "saas/tenant_detail.html", context)


@platform_admin_required
def tenant_edit(request, pk):
    cabinet = get_object_or_404(Cabinet, pk=pk)
    owner_profile = _owner_profile(cabinet)
    owner = owner_profile.user if owner_profile else None
    form = TenantEditForm(request.POST or None, cabinet=cabinet, owner=owner)

    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        cabinet.name = data["cabinet_name"]
        cabinet.city = data["city"]
        cabinet.phone = data["cabinet_phone"]
        cabinet.email = data["cabinet_email"]
        cabinet.address = data["address"]
        cabinet.save()

        if owner is not None:
            owner.first_name = data["owner_first_name"]
            owner.last_name = data["owner_last_name"]
            owner.username = data["owner_username"]
            owner.email = data["owner_email"]
            owner.save()
            owner_profile.phone = data["owner_phone"]
            owner_profile.save(update_fields=["phone"])

        log_action(
            cabinet,
            request.user,
            "Entreprise modifiée",
            "Coordonnées mises à jour par la plateforme",
        )
        messages.success(request, "Les informations de l’entreprise ont été mises à jour.")
        return redirect("platform_tenant_detail", pk=cabinet.pk)

    return render(
        request,
        "saas/tenant_form.html",
        {
            "active_nav": "platform_tenants",
            "form": form,
            "mode": "edit",
            "cabinet": cabinet,
            "owner": owner,
        },
    )


@platform_admin_required
def tenant_subscription(request, pk):
    cabinet = get_object_or_404(Cabinet, pk=pk)
    subscription = get_object_or_404(
        Subscription.objects.select_related("plan", "cabinet"),
        cabinet=cabinet,
    )
    form = SubscriptionActionForm(
        request.POST or None,
        subscription=subscription,
    )

    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        months = data["months"]
        amount = data["amount_fcfa"] or 0
        payment = extend_subscription(
            subscription,
            months=months,
            plan=data["plan"],
            status=data["status"],
            actor=request.user,
            amount=amount,
            method=data["method"],
            reference=data["reference"],
            note=data["note"],
        )
        message = (
            f"Abonnement mis à jour : {subscription.plan.name}, "
            f"statut {subscription.get_status_display().lower()}, "
            f"fin le {subscription.ends_on:%d/%m/%Y}."
        )
        if payment:
            message += f" Paiement de {payment.amount_fcfa} FCFA enregistré."
        if not subscription.is_access_allowed:
            messages.warning(
                request,
                message
                + " Attention : l’accès reste bloqué tant que l’abonnement n’est pas actif et à jour.",
            )
        else:
            messages.success(request, message)
        return redirect("platform_tenant_detail", pk=cabinet.pk)

    return render(
        request,
        "saas/tenant_subscription.html",
        {
            "active_nav": "platform_tenants",
            "cabinet": cabinet,
            "subscription": subscription,
            "form": form,
            "payments": subscription.payments.select_related("recorded_by")[:12],
        },
    )


@platform_admin_required
@require_POST
def tenant_status(request, pk):
    cabinet = get_object_or_404(Cabinet, pk=pk)
    subscription = get_object_or_404(Subscription, cabinet=cabinet)
    action = request.POST.get("action")
    if action == "suspend":
        subscription.status = "suspended"
        subscription.save(update_fields=["status", "updated_at"])
        log_action(cabinet, request.user, "Abonnement suspendu", "Décision de la plateforme")
        messages.warning(request, f"L’accès à {cabinet.name} est suspendu.")
    elif action == "reactivate":
        if subscription.ends_on < timezone.localdate():
            messages.warning(
                request,
                "La période d’abonnement est terminée. Ajoutez des mois avant de réactiver.",
            )
            return redirect("platform_tenant_subscription", pk=cabinet.pk)
        subscription.status = "active"
        subscription.save(update_fields=["status", "updated_at"])
        log_action(cabinet, request.user, "Abonnement réactivé", "Décision de la plateforme")
        messages.success(request, f"L’accès à {cabinet.name} est réactivé.")
    else:
        messages.error(request, "Action inconnue.")
    return redirect("platform_tenant_detail", pk=cabinet.pk)


@platform_admin_required
def tenant_payment(request, pk):
    cabinet = get_object_or_404(Cabinet, pk=pk)
    subscription = Subscription.objects.filter(cabinet=cabinet).first()
    form = PaymentForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        payment = record_payment(
            cabinet,
            amount=data["amount_fcfa"],
            method=data["method"],
            reference=data["reference"],
            note=data["note"],
            actor=request.user,
            subscription=subscription,
            paid_on=data["paid_on"],
        )
        messages.success(
            request,
            f"Paiement de {payment.amount_fcfa} FCFA enregistré pour {cabinet.name}.",
        )
        return redirect("platform_tenant_detail", pk=cabinet.pk)

    return render(
        request,
        "saas/payment_form.html",
        {
            "active_nav": "platform_tenants",
            "cabinet": cabinet,
            "subscription": subscription,
            "form": form,
        },
    )


@platform_admin_required
@require_POST
def tenant_reset_password(request, pk):
    cabinet = get_object_or_404(Cabinet, pk=pk)
    owner_profile = _owner_profile(cabinet)
    if not owner_profile:
        messages.error(request, "Aucun propriétaire rattaché à cette entreprise.")
        return redirect("platform_tenant_detail", pk=cabinet.pk)
    password = reset_owner_password(owner_profile.user, actor=request.user)
    _store_credentials(request, cabinet, owner_profile.user.username, password, "Nouveau mot de passe")
    messages.success(request, "Nouveau mot de passe généré. Il s’affiche une seule fois ci-dessous.")
    return redirect("platform_tenant_detail", pk=cabinet.pk)


@platform_admin_required
@require_POST
def tenant_support(request, pk):
    cabinet = get_object_or_404(Cabinet, pk=pk)
    request.session["support_cabinet_id"] = cabinet.pk
    log_action(
        cabinet,
        request.user,
        "Accès support",
        "Ouverture de l’espace par le super administrateur",
    )
    messages.info(request, f"Mode support : vous consultez l’espace de {cabinet.name}.")
    return redirect("dashboard")


@platform_admin_required
@require_POST
def support_exit(request):
    cabinet_id = request.session.pop("support_cabinet_id", None)
    messages.info(request, "Mode support terminé.")
    if cabinet_id:
        return redirect("platform_tenant_detail", pk=cabinet_id)
    return redirect("platform_dashboard")


@platform_admin_required
def plans(request):
    plan_list = Plan.objects.annotate(subscriber_count=Count("subscriptions")).order_by(
        "sort_order", "price_fcfa", "name"
    )
    return render(
        request,
        "saas/plans.html",
        {"active_nav": "platform_plans", "plans": plan_list},
    )


@platform_admin_required
def plan_create(request):
    form = PlanForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        plan = form.save()
        messages.success(request, f"Le plan {plan.name} est créé.")
        return redirect("platform_plans")
    return render(
        request,
        "saas/plan_form.html",
        {"active_nav": "platform_plans", "form": form, "mode": "create"},
    )


@platform_admin_required
def plan_edit(request, pk):
    plan = get_object_or_404(Plan, pk=pk)
    form = PlanForm(request.POST or None, instance=plan)
    if request.method == "POST" and form.is_valid():
        plan = form.save()
        messages.success(request, f"Le plan {plan.name} est mis à jour.")
        return redirect("platform_plans")
    return render(
        request,
        "saas/plan_form.html",
        {"active_nav": "platform_plans", "form": form, "mode": "edit", "plan": plan},
    )


@platform_admin_required
@require_POST
def plan_toggle(request, pk):
    plan = get_object_or_404(Plan, pk=pk)
    plan.is_active = not plan.is_active
    plan.save(update_fields=["is_active"])
    messages.success(request, f"Le plan {plan.name} est {'activé' if plan.is_active else 'désactivé'}.")
    return redirect("platform_plans")


@platform_admin_required
def payments(request):
    query = request.GET.get("q", "").strip()
    method = request.GET.get("methode", "")
    month = request.GET.get("mois", "")
    payment_qs = Payment.objects.select_related("cabinet", "subscription__plan", "recorded_by")
    if query:
        payment_qs = payment_qs.filter(
            Q(cabinet__name__icontains=query)
            | Q(reference__icontains=query)
            | Q(note__icontains=query)
        )
    if method:
        payment_qs = payment_qs.filter(method=method)
    if month:
        try:
            year, month_number = month.split("-")
            payment_qs = payment_qs.filter(paid_on__year=int(year), paid_on__month=int(month_number))
        except ValueError:
            month = ""
    total = payment_qs.aggregate(total=Sum("amount_fcfa"))["total"] or 0
    paginator = Paginator(payment_qs, 25)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "saas/payments.html",
        {
            "active_nav": "platform_payments",
            "page_obj": page_obj,
            "total": total,
            "query": query,
            "method": method,
            "month": month,
            "methods": Payment.METHOD_CHOICES,
        },
    )


@platform_admin_required
def journal(request):
    query = request.GET.get("q", "").strip()
    cabinet_id = request.GET.get("cabinet", "")
    entries = AuditEntry.objects.select_related("cabinet", "client", "actor").order_by("-created_at")
    if query:
        entries = entries.filter(
            Q(action__icontains=query)
            | Q(detail__icontains=query)
            | Q(actor_name__icontains=query)
            | Q(cabinet__name__icontains=query)
        )
    if cabinet_id:
        entries = entries.filter(cabinet_id=cabinet_id)
    paginator = Paginator(entries, 30)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "saas/journal.html",
        {
            "active_nav": "platform_journal",
            "page_obj": page_obj,
            "query": query,
            "cabinet_id": cabinet_id,
            "cabinets": Cabinet.objects.order_by("name"),
        },
    )


@platform_admin_required
def platform_settings_view(request):
    settings_obj = PlatformSettings.load()
    form = PlatformSettingsForm(request.POST or None, instance=settings_obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Les paramètres de la plateforme sont enregistrés.")
        return redirect("platform_settings")
    return render(
        request,
        "saas/settings.html",
        {"active_nav": "platform_settings", "form": form, "settings_obj": settings_obj},
    )
