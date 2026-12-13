"""Tests de l'espace cabinet : rendu, isolation, dépôts et contrôle SaaS."""

import shutil
import tempfile
from datetime import timedelta
from pathlib import Path

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from saas.models import Payment, Plan, Subscription

from .checklist import items_for
from .models import AuditEntry, Cabinet, Client as PME, Document, UserProfile
from .periods import current_period

MEDIA_ROOT = tempfile.mkdtemp(prefix="seben-tests-")


@override_settings(
    MEDIA_ROOT=MEDIA_ROOT,
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
)
class CabinetBaseTest(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        today = timezone.localdate()
        self.period = current_period()
        self.plan = Plan.objects.create(
            name="Pro test",
            price_fcfa=30000,
            max_clients=5,
            max_users=2,
        )
        self.cabinet = Cabinet.objects.create(
            name="Cabinet Test",
            city="Bamako",
            phone="+223 20 00 00 00",
        )
        self.user = User.objects.create_user("proprietaire", password="motdepasse2026")
        UserProfile.objects.update_or_create(
            user=self.user,
            defaults={"cabinet": self.cabinet, "role": "associe"},
        )
        self.subscription = Subscription.objects.create(
            cabinet=self.cabinet,
            plan=self.plan,
            status="active",
            starts_on=today - timedelta(days=10),
            ends_on=today + timedelta(days=20),
        )
        self.pme = PME.objects.create(
            cabinet=self.cabinet,
            name="Sahel Distribution SARL",
            short_name="Sahel Distribution",
            regime="reel",
            sector="Commerce",
            contact_name="Aïssata Traoré",
            phone="+223 76 00 00 00",
        )
        self.item = items_for("reel")[0]
        self.client.login(username="proprietaire", password="motdepasse2026")


class DashboardTests(CabinetBaseTest):
    def test_dashboard_renders(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sahel Distribution")
        self.assertContains(response, "Tableau de bord")

    def test_clients_list_filters(self):
        response = self.client.get(reverse("clients"), {"q": "Sahel"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sahel Distribution")

        response = self.client.get(reverse("clients"), {"q": "introuvable"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Aucun client trouvé")


class ClientTests(CabinetBaseTest):
    def test_create_client(self):
        response = self.client.post(
            reverse("client_create"),
            {
                "name": "Pharmacie du Fleuve",
                "short_name": "Pharmacie",
                "legal_form": "SARL",
                "regime": "reel",
                "sector": "Pharmacie",
                "nif": "012345678 X",
                "rccm": "",
                "contact_name": "Dr Sangaré",
                "phone": "+223 66 00 00 00",
                "email": "",
                "address": "Bamako",
                "employees": 4,
                "started_on": "",
                "status": "actif",
                "portal_enabled": "on",
                "notes": "",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(PME.objects.filter(cabinet=self.cabinet, name="Pharmacie du Fleuve").exists())
        self.assertTrue(
            AuditEntry.objects.filter(cabinet=self.cabinet, action="Client ajouté").exists()
        )

    def test_create_client_blocked_at_plan_limit(self):
        for index in range(4):
            PME.objects.create(cabinet=self.cabinet, name=f"Client {index}", regime="reel")
        response = self.client.get(reverse("client_create"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("billing"))

    def test_cannot_open_other_cabinet_client(self):
        other = Cabinet.objects.create(name="Autre cabinet")
        foreign = PME.objects.create(cabinet=other, name="Client privé", regime="reel")
        response = self.client.get(reverse("client_detail", args=[foreign.pk]))
        self.assertEqual(response.status_code, 404)

    def test_archive_client(self):
        response = self.client.post(reverse("client_toggle_status", args=[self.pme.pk]))
        self.assertEqual(response.status_code, 302)
        self.pme.refresh_from_db()
        self.assertEqual(self.pme.status, "archive")
        self.assertTrue(
            AuditEntry.objects.filter(cabinet=self.cabinet, action="Client archivé").exists()
        )

    def test_regenerate_portal_invalidates_old_token(self):
        old_token = self.pme.access_token
        response = self.client.post(reverse("regenerate_portal", args=[self.pme.pk]))
        self.assertEqual(response.status_code, 302)
        self.pme.refresh_from_db()
        self.assertNotEqual(self.pme.access_token, old_token)


class CollecteTests(CabinetBaseTest):
    def test_set_item_status(self):
        response = self.client.post(
            reverse("item_status", args=[self.pme.pk, self.period, self.item.code]),
            {"status": "verified"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            AuditEntry.objects.filter(cabinet=self.cabinet, action="Pièce vérifiée").exists()
        )
        status = (
            self.pme.periods.get(period=self.period)
            .items.get(item_code=self.item.code)
            .status
        )
        self.assertEqual(status, "verified")

    def test_invalid_status_rejected(self):
        response = self.client.post(
            reverse("item_status", args=[self.pme.pk, self.period, self.item.code]),
            {"status": "pirate"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            AuditEntry.objects.filter(cabinet=self.cabinet, action="Pièce vérifiée").exists()
        )

    def test_upload_valid_document(self):
        upload = SimpleUploadedFile("facture.pdf", b"%PDF-1.4 contenu", content_type="application/pdf")
        response = self.client.post(
            reverse("upload_document", args=[self.pme.pk, self.period, self.item.code]),
            {"file": upload},
        )
        self.assertEqual(response.status_code, 302)
        document = Document.objects.get(period__client=self.pme)
        self.assertEqual(document.source, "cabinet")
        self.assertEqual(document.original_name, "facture.pdf")
        self.assertTrue(Path(document.file.path).exists())

        download = self.client.get(reverse("document_download", args=[document.pk]))
        self.assertEqual(download.status_code, 200)

    def test_upload_rejects_bad_extension(self):
        upload = SimpleUploadedFile("script.exe", b"MZ", content_type="application/octet-stream")
        response = self.client.post(
            reverse("upload_document", args=[self.pme.pk, self.period, self.item.code]),
            {"file": upload},
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Document.objects.filter(period__client=self.pme).exists())

    def test_document_download_is_tenant_scoped(self):
        other = Cabinet.objects.create(name="Autre cabinet")
        foreign_client = PME.objects.create(cabinet=other, name="PME étrangère", regime="reel")
        period = foreign_client.periods.create(period=self.period)
        document = Document.objects.create(
            period=period,
            item_code=self.item.code,
            file="demo/secret.txt",
            original_name="secret.txt",
            size=10,
        )
        response = self.client.get(reverse("document_download", args=[document.pk]))
        self.assertEqual(response.status_code, 404)

    def test_notes_are_saved(self):
        response = self.client.post(
            reverse("save_notes", args=[self.pme.pk, self.period]),
            {"notes": "Relancer le gérant pour le relevé bancaire."},
        )
        self.assertEqual(response.status_code, 302)
        period = self.pme.periods.get(period=self.period)
        self.assertIn("relevé bancaire", period.notes)

    def test_reminder_renders_whatsapp_link(self):
        response = self.client.get(reverse("reminder", args=[self.pme.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "wa.me/22376000000")

    def test_reminder_sent_is_logged(self):
        response = self.client.post(
            reverse("reminder_sent", args=[self.pme.pk]),
            {"period": self.period},
        )
        self.assertEqual(response.status_code, 302)
        period = self.pme.periods.get(period=self.period)
        self.assertIsNotNone(period.last_reminder_at)
        self.assertTrue(
            AuditEntry.objects.filter(cabinet=self.cabinet, action="Relance WhatsApp").exists()
        )


class PortalTests(CabinetBaseTest):
    def setUp(self):
        super().setUp()
        self.client.logout()

    def test_portal_accessible_without_login(self):
        response = self.client.get(reverse("portal", args=[self.pme.access_token]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sahel Distribution")
        self.assertNotIn("Connexion", response.content.decode())

    def test_portal_deposit_creates_client_document(self):
        upload = SimpleUploadedFile("recu.jpg", b"\xff\xd8\xff image", content_type="image/jpeg")
        response = self.client.post(
            reverse("portal", args=[self.pme.access_token]),
            {"period": self.period, "item_code": self.item.code, "file": upload},
        )
        self.assertEqual(response.status_code, 302)
        document = Document.objects.get(period__client=self.pme)
        self.assertEqual(document.source, "client")
        entry = AuditEntry.objects.get(cabinet=self.cabinet, action="Document déposé")
        self.assertEqual(entry.actor_name, "Client (portail)")

    def test_portal_blocked_when_subscription_expired(self):
        self.subscription.ends_on = timezone.localdate() - timedelta(days=1)
        self.subscription.save(update_fields=["ends_on"])
        response = self.client.get(reverse("portal", args=[self.pme.access_token]))
        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "momentanément fermé", status_code=403)

    def test_bad_token_returns_404(self):
        response = self.client.get(
            reverse("portal", args=["00000000-0000-0000-0000-000000000000"])
        )
        self.assertEqual(response.status_code, 404)


class AccessControlTests(CabinetBaseTest):
    def test_expired_subscription_redirects_to_billing(self):
        self.subscription.ends_on = timezone.localdate() - timedelta(days=1)
        self.subscription.save(update_fields=["ends_on"])
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("billing"))

    def test_suspended_subscription_redirects_to_billing(self):
        self.subscription.status = "suspended"
        self.subscription.save(update_fields=["status"])
        response = self.client.get(reverse("clients"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("billing"))

    def test_billing_page_stays_accessible_when_blocked(self):
        self.subscription.ends_on = timezone.localdate() - timedelta(days=1)
        self.subscription.save(update_fields=["ends_on"])
        response = self.client.get(reverse("billing"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "abonnement a expiré")

    def test_anonymous_redirected_to_login(self):
        self.client.logout()
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_superuser_support_mode_opens_cabinet(self):
        admin = User.objects.create_superuser("emanuel", "emanuel@seben.ml", "motdepasse2026")
        self.client.force_login(admin)
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("platform_dashboard"))

        response = self.client.post(reverse("platform_tenant_support", args=[self.cabinet.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("dashboard"))

        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Mode support")
        self.assertContains(response, "Cabinet Test")

    def test_export_clients_csv(self):
        response = self.client.get(reverse("export_clients_csv"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv; charset=utf-8")
        self.assertIn("Sahel Distribution", response.content.decode("utf-8-sig"))

    def test_export_backup_json(self):
        response = self.client.get(reverse("export_backup"))
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["cabinet"]["name"], "Cabinet Test")
        self.assertEqual(len(payload["clients"]), 1)


class SubscriptionLimitTests(CabinetBaseTest):
    def test_plan_limit_blocks_new_client_form(self):
        self.assertTrue(self.subscription.can_add_client())
        PME.objects.create(cabinet=self.cabinet, name="Client 2", regime="reel")
        PME.objects.create(cabinet=self.cabinet, name="Client 3", regime="reel")
        PME.objects.create(cabinet=self.cabinet, name="Client 4", regime="reel")
        PME.objects.create(cabinet=self.cabinet, name="Client 5", regime="reel")
        self.assertFalse(self.subscription.can_add_client())

    def test_payment_is_linked_to_subscription(self):
        payment = Payment.objects.create(
            cabinet=self.cabinet,
            subscription=self.subscription,
            amount_fcfa=30000,
            method="orange_money",
        )
        self.assertEqual(payment.subscription, self.subscription)
        self.assertIn("30", str(payment))
