from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="platform_dashboard"),
    path("entreprises/", views.tenants, name="platform_tenants"),
    path("entreprises/nouvelle/", views.tenant_create, name="platform_tenant_create"),
    path("entreprises/<int:pk>/", views.tenant_detail, name="platform_tenant_detail"),
    path("entreprises/<int:pk>/modifier/", views.tenant_edit, name="platform_tenant_edit"),
    path("entreprises/<int:pk>/abonnement/", views.tenant_subscription, name="platform_tenant_subscription"),
    path("entreprises/<int:pk>/statut/", views.tenant_status, name="platform_tenant_status"),
    path("entreprises/<int:pk>/paiement/", views.tenant_payment, name="platform_tenant_payment"),
    path("entreprises/<int:pk>/mot-de-passe/", views.tenant_reset_password, name="platform_tenant_reset_password"),
    path("entreprises/<int:pk>/support/", views.tenant_support, name="platform_tenant_support"),
    path("sortir-support/", views.support_exit, name="support_exit"),
    path("plans/", views.plans, name="platform_plans"),
    path("plans/nouveau/", views.plan_create, name="platform_plan_create"),
    path("plans/<int:pk>/", views.plan_edit, name="platform_plan_edit"),
    path("plans/<int:pk>/activer/", views.plan_toggle, name="platform_plan_toggle"),
    path("paiements/", views.payments, name="platform_payments"),
    path("journal/", views.journal, name="platform_journal"),
    path("parametres/", views.platform_settings_view, name="platform_settings"),
]
