"""Tests de la console super administrateur et des abonnements."""

from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from core.models import Cabinet, Client as PME, UserProfile

from .models import Payment, Plan, PlatformSettings, Subscription
from .services import add_months_date, create_tenant


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class PlatformBaseTest(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("emanuel", "emanuel@seben.ml", "motdepasse2026")
        self.plan = Plan.objects.create(
            name="Pro test",
            price_fcfa=30000,
            max_clients=10,
            max_users=4,
            features="Collecte\nRelances",
        )
        PlatformSettings.load()
        self.client.force_login(self.admin)

    def make_tenant(self, name="Cabinet Démo", username="fanta", status="active"):
        cabinet = Cabinet.objects.create(name=name, city="Bamako")
        user = User.objects.create_user(username, password="motdepasse2026")
        UserProfile.objects.update_or_create(
            user=user, defaults={"cabinet": cabinet, "role": "associe"}
        )
        subscription = Subscription.objects.create(
            cabinet=cabinet,
            plan=self.plan,
            status=status,
            starts_on=timezone.localdate() - timedelta(days=5),
            ends_on=timezone.localdate() + timedelta(days=25),
        )
        return cabinet, user, subscription


class PlatformAccessTests(PlatformBaseTest):
    def test_superuser_can_open_console(self):
        for name in (
            "platform_dashboard",
            "platform_tenants",
            "platform_plans",
            "platform_payments",
            "platform_journal",
            "platform_settings",
        ):
            with self.subTest(view=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)

    def test_regular_user_is_redirected_to_cabinet(self):
        cabinet, user, _ = self.make_tenant()
        self.client.force_login(user)
        response = self.client.get(reverse("platform_dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("dashboard"))

    def test_anonymous_is_redirected_to_login(self):
        self.client.logout()
        response = self.client.get(reverse("platform_dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)


class TenantManagementTests(PlatformBaseTest):
    def test_create_tenant_from_console(self):
        response = self.client.post(
            reverse("platform_tenant_create"),
            {
                "cabinet_name": "Cabinet Nouveau",
                "city": "Bamako",
                "cabinet_phone": "+223 20 00 00 01",
                "cabinet_email": "contact@nouveau.ml",
                "address": "Hamdallaye",
                "owner_first_name": "Fanta",
                "owner_last_name": "Diarra",
                "owner_username": "fanta",
                "owner_email": "fanta@nouveau.ml",
                "owner_phone": "+223 76 00 00 01",
                "plan": self.plan.pk,
                "duration_months": "3",
                "start_with_trial": "",
            },
        )
        self.assertEqual(response.status_code, 302)
        cabinet = Cabinet.objects.get(name="Cabinet Nouveau")
        self.assertEqual(response.url, reverse("platform_tenant_detail", args=[cabinet.pk]))
        owner = User.objects.get(username="fanta")
        self.assertEqual(owner.profile.cabinet, cabinet)
        subscription = cabinet.subscription
        self.assertEqual(subscription.status, "active")
        self.assertEqual(subscription.plan, self.plan)
        self.assertGreater(subscription.ends_on, timezone.localdate())

    def test_create_tenant_with_trial(self):
        self.client.post(
            reverse("platform_tenant_create"),
            {
                "cabinet_name": "Cabinet Essai",
                "city": "Ségou",
                "owner_first_name": "Modibo",
                "owner_last_name": "Keïta",
                "owner_username": "modibo",
                "plan": self.plan.pk,
                "duration_months": "1",
                "start_with_trial": "on",
            },
        )
        cabinet = Cabinet.objects.get(name="Cabinet Essai")
        self.assertEqual(cabinet.subscription.status, "trial")

    def test_detail_page_shows_credentials_once(self):
        cabinet, owner, _ = self.make_tenant()
        response = self.client.post(reverse("platform_tenant_reset_password", args=[cabinet.pk]))
        self.assertEqual(response.status_code, 302)
        response = self.client.get(reverse("platform_tenant_detail", args=[cabinet.pk]))
        self.assertContains(response, "Nouveau mot de passe")
        self.assertContains(response, owner.username)

        response = self.client.get(reverse("platform_tenant_detail", args=[cabinet.pk]))
        self.assertNotContains(response, "Nouveau mot de passe")

    def test_tenant_edit_updates_cabinet_and_owner(self):
        cabinet, owner, _ = self.make_tenant()
        response = self.client.post(
            reverse("platform_tenant_edit", args=[cabinet.pk]),
            {
                "cabinet_name": "Cabinet Renommé",
                "city": "Kayes",
                "cabinet_phone": "+223 20 00 00 02",
                "cabinet_email": "contact@renomme.ml",
                "address": "Kayes centre",
                "owner_first_name": "Fanta",
                "owner_last_name": "Diarra",
                "owner_username": "fanta",
                "owner_email": "fanta@renomme.ml",
                "owner_phone": "+223 76 00 00 02",
            },
        )
        self.assertEqual(response.status_code, 302)
        cabinet.refresh_from_db()
        self.assertEqual(cabinet.name, "Cabinet Renommé")
        self.assertEqual(cabinet.city, "Kayes")

    def test_suspend_and_reactivate(self):
        cabinet, owner, subscription = self.make_tenant()
        response = self.client.post(
            reverse("platform_tenant_status", args=[cabinet.pk]),
            {"action": "suspend"},
        )
        self.assertEqual(response.status_code, 302)
        subscription.refresh_from_db()
        self.assertEqual(subscription.status, "suspended")

        response = self.client.post(
            reverse("platform_tenant_status", args=[cabinet.pk]),
            {"action": "reactivate"},
        )
        subscription.refresh_from_db()
        self.assertEqual(subscription.status, "active")

    def test_reactivate_expired_asks_for_extension(self):
        cabinet, owner, subscription = self.make_tenant()
        subscription.ends_on = timezone.localdate() - timedelta(days=2)
        subscription.save(update_fields=["ends_on"])
        response = self.client.post(
            reverse("platform_tenant_status", args=[cabinet.pk]),
            {"action": "reactivate"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.url, reverse("platform_tenant_subscription", args=[cabinet.pk])
        )
        subscription.refresh_from_db()
        self.assertEqual(subscription.status, "active")


class SubscriptionManagementTests(PlatformBaseTest):
    def test_extend_subscription_with_payment(self):
        cabinet, owner, subscription = self.make_tenant()
        old_end = subscription.ends_on
        response = self.client.post(
            reverse("platform_tenant_subscription", args=[cabinet.pk]),
            {
                "plan": self.plan.pk,
                "months": "3",
                "status": "active",
                "amount_fcfa": "30000",
                "method": "orange_money",
                "reference": "OM-2026-9999",
                "note": "Renouvellement trimestriel",
            },
        )
        self.assertEqual(response.status_code, 302)
        subscription.refresh_from_db()
        self.assertGreater(subscription.ends_on, old_end)
        self.assertEqual(subscription.status, "active")
        payment = Payment.objects.get(cabinet=cabinet)
        self.assertEqual(payment.amount_fcfa, 30000)
        self.assertEqual(payment.reference, "OM-2026-9999")

    def test_standalone_payment(self):
        cabinet, owner, subscription = self.make_tenant()
        response = self.client.post(
            reverse("platform_tenant_payment", args=[cabinet.pk]),
            {
                "amount_fcfa": "15000",
                "method": "moov_money",
                "reference": "MM-001",
                "paid_on": timezone.localdate().isoformat(),
                "note": "Acompte",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Payment.objects.get(cabinet=cabinet).amount_fcfa, 15000)

    def test_plan_change_on_renewal(self):
        cabinet, owner, subscription = self.make_tenant()
        new_plan = Plan.objects.create(name="Cabinet+ test", price_fcfa=60000, max_clients=None)
        self.client.post(
            reverse("platform_tenant_subscription", args=[cabinet.pk]),
            {
                "plan": new_plan.pk,
                "months": "1",
                "status": "active",
                "amount_fcfa": "0",
                "method": "especes",
            },
        )
        subscription.refresh_from_db()
        self.assertEqual(subscription.plan, new_plan)

    def test_expired_subscription_is_blocked_in_cabinet(self):
        cabinet, owner, subscription = self.make_tenant()
        subscription.status = "active"
        subscription.ends_on = timezone.localdate() - timedelta(days=1)
        subscription.save(update_fields=["status", "ends_on"])
        self.assertEqual(subscription.effective_status, "expired")
        self.assertFalse(subscription.is_access_allowed)

        self.client.force_login(owner)
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("billing"))


class PlanManagementTests(PlatformBaseTest):
    def test_create_plan(self):
        response = self.client.post(
            reverse("platform_plan_create"),
            {
                "name": "Essentiel test",
                "description": "Petit cabinet",
                "price_fcfa": "15000",
                "max_clients": "10",
                "max_users": "2",
                "features": "Collecte\nRelances",
                "sort_order": "1",
            },
        )
        self.assertEqual(response.status_code, 302)
        plan = Plan.objects.get(name="Essentiel test")
        self.assertEqual(plan.code, "essentiel-test")
        self.assertEqual(plan.feature_list, ["Collecte", "Relances"])

    def test_toggle_plan(self):
        response = self.client.post(reverse("platform_plan_toggle", args=[self.plan.pk]))
        self.assertEqual(response.status_code, 302)
        self.plan.refresh_from_db()
        self.assertFalse(self.plan.is_active)

    def test_tenant_creation_requires_active_plan(self):
        self.plan.is_active = False
        self.plan.save(update_fields=["is_active"])
        response = self.client.get(reverse("platform_tenant_create"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("platform_plans"))


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class ServiceTests(TestCase):
    def test_add_months_handles_month_end(self):
        from datetime import date

        self.assertEqual(add_months_date(date(2026, 3, 31), 1), date(2026, 4, 30))
        self.assertEqual(add_months_date(date(2026, 1, 31), 1), date(2026, 2, 28))
        self.assertEqual(add_months_date(date(2026, 12, 15), 3), date(2027, 3, 15))

    def test_create_tenant_returns_password_and_profile(self):
        plan = Plan.objects.create(name="Test", price_fcfa=1000)
        actor = User.objects.create_superuser("root", "root@seben.ml", "motdepasse2026")
        cabinet, user, password, subscription = create_tenant(
            cabinet_data={"name": "Nouveau cabinet", "city": "Bamako"},
            owner_data={
                "first_name": "Awa",
                "last_name": "Coulibaly",
                "username": "awa",
                "email": "awa@test.ml",
                "phone": "+223 76 00 00 00",
            },
            plan=plan,
            months=6,
            actor=actor,
        )
        self.assertTrue(password)
        self.assertTrue(user.check_password(password))
        self.assertEqual(user.profile.cabinet, cabinet)
        self.assertEqual(subscription.status, "active")
        self.assertTrue(
            cabinet.audit_entries.filter(action="Espace entreprise créé").exists()
        )

    def test_subscription_usage_percentages(self):
        plan = Plan.objects.create(name="Mini", price_fcfa=5000, max_clients=2, max_users=4)
        cabinet = Cabinet.objects.create(name="Cabinet usage")
        Subscription.objects.create(
            cabinet=cabinet,
            plan=plan,
            status="active",
            ends_on=timezone.localdate() + timedelta(days=3),
        )
        PME.objects.create(cabinet=cabinet, name="Un", regime="reel")
        self.assertEqual(cabinet.subscription.clients_usage_pct(), 50)
        self.assertEqual(cabinet.subscription.users_usage_pct(), 0)
        self.assertTrue(cabinet.subscription.can_add_client())
