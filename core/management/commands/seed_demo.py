"""Commande de démonstration : un jeu de données crédible pour la soutenance.

Usage :
    python manage.py seed_demo
    python manage.py seed_demo --reset   # supprime les données de démo avant

Comptes créés :
    emanuel / seben2026   super administrateur de la plateforme
    fanta   / seben2026   propriétaire du cabinet Fanta Diarra Conseil (Bamako)
    modibo  / seben2026   propriétaire de Sahel Expertise Comptable (Ségou)
"""

from datetime import date, timedelta
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone

from core.checklist import get_item
from core.models import AuditEntry, Cabinet, Client, Document, UserProfile
from core.periods import current_period, month_label
from core.services import ensure_period, log_action
from saas.models import Payment, Plan, PlatformSettings, Subscription
from saas.services import add_months_date

DEMO_PASSWORD = "seben2026"

CABINETS = [
    {
        "name": "Cabinet Fanta Diarra Conseil",
        "city": "Bamako",
        "phone": "+223 20 22 45 67",
        "email": "contact@fanta-conseil.ml",
        "address": "Hamdallaye ACI 2000, Bamako",
        "owner": ("Fanta", "Diarra", "fanta"),
        "plan": "pro",
        "state": "active",
        "demo": True,
    },
    {
        "name": "Sahel Expertise Comptable",
        "city": "Ségou",
        "phone": "+223 76 12 34 56",
        "email": "accueil@sahel-expertise.ml",
        "address": "Quartier Administratif, Ségou",
        "owner": ("Modibo", "Keïta", "modibo"),
        "plan": "essentiel",
        "state": "trial",
        "demo": True,
    },
    {
        "name": "Bamako Audit & Conseil",
        "city": "Bamako",
        "phone": "+223 66 78 90 12",
        "email": "info@bamako-audit.ml",
        "address": "Badalabougou Est, Bamako",
        "owner": ("Aminata", "Touré", "aminata"),
        "plan": "essentiel",
        "state": "expired",
        "demo": True,
    },
    {
        "name": "Office Comptable de Sikasso",
        "city": "Sikasso",
        "phone": "+223 70 11 22 33",
        "email": "contact@office-sikasso.ml",
        "address": "Sikasso, près du grand marché",
        "owner": ("Bakary", "Coulibaly", "bakary"),
        "plan": "cabinet",
        "state": "suspended",
        "demo": True,
    },
    {
        "name": "Mopti Gestion SARL",
        "city": "Mopti",
        "phone": "+223 74 55 66 77",
        "email": "gestion@mopti-conseil.ml",
        "address": "Sévaré, Mopti",
        "owner": ("Oumar", "Diallo", "oumar"),
        "plan": "essentiel",
        "state": "active",
        "demo": True,
    },
]

CLIENTS = [
    {
        "cabinet": 0,
        "name": "Sahel Distribution SARL",
        "short_name": "Sahel Distribution",
        "legal_form": "SARL",
        "regime": "reel",
        "sector": "Commerce",
        "nif": "012345678 X",
        "rccm": "MA.BKO.2019.B.1234",
        "contact_name": "Aïssata Traoré",
        "phone": "+223 76 55 44 33",
        "email": "aissata@saheldistribution.ml",
        "address": "Sotrama, Bamako",
        "employees": 12,
        "started_on": date(2019, 5, 12),
        "verified": 5,
        "received": 2,
        "last_reminder_days": 9,
    },
    {
        "cabinet": 0,
        "name": "Pharmacie du Fleuve",
        "short_name": "Pharmacie du Fleuve",
        "legal_form": "SARL",
        "regime": "reel",
        "sector": "Pharmacie",
        "nif": "045678901 Y",
        "rccm": "MA.BKO.2021.B.0456",
        "contact_name": "Dr Cheick Sangaré",
        "phone": "+223 66 44 22 11",
        "email": "contact@pharmacie-fleuve.ml",
        "address": "Quinzambougou, Bamako",
        "employees": 6,
        "started_on": date(2021, 2, 3),
        "verified": 8,
        "received": 0,
        "last_reminder_days": None,
    },
    {
        "cabinet": 0,
        "name": "Atelier Couture Faso Danfani",
        "short_name": "Faso Danfani",
        "legal_form": "ETS",
        "regime": "synthetique",
        "sector": "Textile",
        "nif": "078901234 Z",
        "rccm": "MA.BKO.2022.B.0789",
        "contact_name": "Mariam Traoré",
        "phone": "+223 75 33 22 11",
        "email": "",
        "address": "Faso Kanu, Bamako",
        "employees": 3,
        "started_on": date(2022, 8, 15),
        "verified": 2,
        "received": 1,
        "last_reminder_days": 3,
    },
    {
        "cabinet": 0,
        "name": "Bamako Digital Services",
        "short_name": "Bamako Digital",
        "legal_form": "SAS",
        "regime": "reel",
        "sector": "Services numériques",
        "nif": "023456789 A",
        "rccm": "MA.BKO.2023.B.0234",
        "contact_name": "Ibrahim Maïga",
        "phone": "+223 78 99 88 77",
        "email": "ibrahim@bamakodigital.ml",
        "address": "Niamakoro, Bamako",
        "employees": 9,
        "started_on": date(2023, 1, 20),
        "verified": 4,
        "received": 2,
        "last_reminder_days": 12,
    },
    {
        "cabinet": 0,
        "name": "Garage Faso Auto",
        "short_name": "Faso Auto",
        "legal_form": "SARL",
        "regime": "synthetique",
        "sector": "Garage",
        "nif": "056789012 B",
        "rccm": "",
        "contact_name": "Seydou Doumbia",
        "phone": "+223 71 22 33 44",
        "email": "",
        "address": "Kalaban Coura, Bamako",
        "employees": 4,
        "started_on": date(2020, 11, 2),
        "verified": 0,
        "received": 1,
        "last_reminder_days": None,
    },
    {
        "cabinet": 0,
        "name": "École Les Palmiers",
        "short_name": "Les Palmiers",
        "legal_form": "Association",
        "regime": "synthetique",
        "sector": "Éducation",
        "nif": "089012345 C",
        "rccm": "MA.BKO.2018.B.0890",
        "contact_name": "Mme Konaté",
        "phone": "+223 65 77 88 99",
        "email": "direction@lespalmiers.ml",
        "address": "Sabalibougou, Bamako",
        "employees": 15,
        "started_on": date(2018, 9, 1),
        "verified": 3,
        "received": 0,
        "last_reminder_days": 21,
    },
    {
        "cabinet": 1,
        "name": "Ségou Céréales SARL",
        "short_name": "Ségou Céréales",
        "legal_form": "SARL",
        "regime": "reel",
        "sector": "Agro-alimentaire",
        "nif": "067890123 X",
        "rccm": "MA.SEG.2020.B.0123",
        "contact_name": "Daouda Traoré",
        "phone": "+223 76 44 55 66",
        "email": "daouda@segou-cereales.ml",
        "address": "Zone industrielle, Ségou",
        "employees": 18,
        "started_on": date(2020, 3, 9),
        "verified": 6,
        "received": 1,
        "last_reminder_days": 6,
    },
    {
        "cabinet": 1,
        "name": "Hôtel Djoliba",
        "short_name": "Hôtel Djoliba",
        "legal_form": "SARL",
        "regime": "reel",
        "sector": "Hôtellerie",
        "nif": "034567890 W",
        "rccm": "MA.SEG.2017.B.0345",
        "contact_name": "Fatoumata Cissé",
        "phone": "+223 74 12 13 14",
        "email": "reservation@hotel-djoliba.ml",
        "address": "Bord du fleuve, Ségou",
        "employees": 22,
        "started_on": date(2017, 6, 1),
        "verified": 9,
        "received": 0,
        "last_reminder_days": None,
    },
    {
        "cabinet": 2,
        "name": "Mali Marketing SARL",
        "short_name": "Mali Marketing",
        "legal_form": "SARL",
        "regime": "reel",
        "sector": "Services",
        "nif": "091234567 D",
        "rccm": "MA.BKO.2022.B.0912",
        "contact_name": "Kadidia Touré",
        "phone": "+223 79 88 77 66",
        "email": "contact@malimarketing.ml",
        "address": "ACI 2000, Bamako",
        "employees": 5,
        "started_on": date(2022, 4, 4),
        "verified": 0,
        "received": 0,
        "last_reminder_days": None,
    },
    {
        "cabinet": 3,
        "name": "Sikasso Coton SA",
        "short_name": "Sikasso Coton",
        "legal_form": "SA",
        "regime": "reel",
        "sector": "Coton",
        "nif": "012398765 E",
        "rccm": "MA.SIK.2016.B.0123",
        "contact_name": "Abdoulaye Sidibé",
        "phone": "+223 70 33 44 55",
        "email": "contact@sikassocoton.ml",
        "address": "Zone cotonnière, Sikasso",
        "employees": 120,
        "started_on": date(2016, 2, 15),
        "verified": 7,
        "received": 1,
        "last_reminder_days": 8,
    },
]


class Command(BaseCommand):
    help = "Crée un jeu de données de démonstration réaliste pour Sèbèn."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Supprime les cabinets de démonstration existants avant de recréer.",
        )

    def handle(self, *args, **options):
        if options["reset"]:
            deleted = Cabinet.objects.filter(demo=True).delete()
            demo_dir = Path(settings.MEDIA_ROOT) / "demo"
            if demo_dir.exists():
                for file in demo_dir.glob("*"):
                    if file.is_file():
                        file.unlink()
            self.stdout.write(self.style.WARNING(f"Données de démonstration supprimées : {deleted}"))

        settings_obj = PlatformSettings.load()
        settings_obj.product_name = "Sèbèn"
        settings_obj.support_email = "support@seben.ml"
        settings_obj.support_phone = "+223 76 00 00 00"
        settings_obj.trial_days = 14
        settings_obj.invoice_footer = "Merci pour votre confiance. Conservez ce reçu pour votre comptabilité."
        settings_obj.save()

        emanuel = self._super_admin()
        plans = self._plans()
        cabinets = self._cabinets(plans)
        self._team(cabinets)
        self._clients(cabinets, emanuel)
        self._journal(cabinets)
        self._payments(cabinets, plans, emanuel)

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("=" * 62))
        self.stdout.write(self.style.SUCCESS("  Démonstration Sèbèn prête"))
        self.stdout.write(self.style.SUCCESS("=" * 62))
        self.stdout.write("  Super administrateur : emanuel / seben2026")
        self.stdout.write("  Cabinet Bamako       : fanta / seben2026")
        self.stdout.write("  Cabinet Ségou        : modibo / seben2026")
        self.stdout.write("")
        self.stdout.write("  Console plateforme   : http://127.0.0.1:8000/plateforme/")
        self.stdout.write("  Espace cabinet       : http://127.0.0.1:8000/")
        self.stdout.write(self.style.SUCCESS("=" * 62))

    # ------------------------------------------------------------------

    def _super_admin(self):
        user, created = User.objects.get_or_create(
            username="emanuel",
            defaults={
                "first_name": "Emanuel",
                "last_name": "DEMBELE",
                "email": "emanuel@seben.ml",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        user.is_staff = True
        user.is_superuser = True
        user.set_password(DEMO_PASSWORD)
        user.save()
        UserProfile.objects.update_or_create(
            user=user,
            defaults={"cabinet": None, "role": "associe", "phone": "+223 76 00 00 00"},
        )
        action = "Compte super administrateur prêt"
        self.stdout.write(f"  {action} : {user.username}")
        return user

    def _plans(self):
        definitions = [
            {
                "code": "essentiel",
                "name": "Essentiel",
                "description": "Pour un comptable indépendant qui démarre.",
                "price_fcfa": 15000,
                "max_clients": 10,
                "max_users": 2,
                "features": "10 clients actifs\n2 utilisateurs\nCollecte des pièces\nÉchéances TVA, ITS, INPS\nRelance WhatsApp\nJournal d’audit",
                "sort_order": 1,
            },
            {
                "code": "pro",
                "name": "Pro",
                "description": "Pour un cabinet de 3 à 8 personnes.",
                "price_fcfa": 30000,
                "max_clients": 40,
                "max_users": 8,
                "features": "40 clients actifs\n8 utilisateurs\nPortail client sans compte\nExports CSV et sauvegarde JSON\nRelances illimitées\nJournal d’audit complet",
                "sort_order": 2,
            },
            {
                "code": "cabinet",
                "name": "Cabinet+",
                "description": "Pour les cabinets structurés et multi-sites.",
                "price_fcfa": 60000,
                "max_clients": None,
                "max_users": None,
                "features": "Clients illimités\nUtilisateurs illimités\nTous les exports\nAccompagnement prioritaire\nParamétrage des échéances\nÉvolutions sur mesure",
                "sort_order": 3,
            },
            {
                "code": "essai",
                "name": "Essai découverte",
                "description": "Plan utilisé pendant la période d’essai.",
                "price_fcfa": 0,
                "max_clients": 5,
                "max_users": 1,
                "features": "5 clients\n1 utilisateur\n14 jours d’essai\nCollecte et relances",
                "sort_order": 0,
                "is_active": False,
            },
        ]
        plans = {}
        for data in definitions:
            code = data.pop("code")
            is_active = data.pop("is_active", True)
            plan, _ = Plan.objects.update_or_create(
                code=code,
                defaults={**data, "is_active": is_active},
            )
            plans[code] = plan
        self.stdout.write(f"  {len(plans)} plans commerciaux configurés")
        return plans

    def _cabinets(self, plans):
        cabinets = []
        today = timezone.localdate()
        for index, data in enumerate(CABINETS):
            first_name, last_name, username = data["owner"]
            cabinet, _ = Cabinet.objects.update_or_create(
                name=data["name"],
                defaults={
                    "city": data["city"],
                    "phone": data["phone"],
                    "email": data["email"],
                    "address": data["address"],
                    "demo": True,
                },
            )
            owner, _ = User.objects.get_or_create(
                username=username,
                defaults={"first_name": first_name, "last_name": last_name, "email": data["email"]},
            )
            owner.first_name = first_name
            owner.last_name = last_name
            owner.email = data["email"]
            if username != "emanuel":
                owner.set_password(DEMO_PASSWORD)
            owner.save()
            UserProfile.objects.update_or_create(
                user=owner,
                defaults={"cabinet": cabinet, "role": "associe", "phone": data["phone"]},
            )

            plan = plans[data["plan"]]
            state = data["state"]
            if state == "active":
                starts_on = add_months_date(today, -2)
                ends_on = add_months_date(today, 1) + timedelta(days=12)
                status = "active"
            elif state == "trial":
                starts_on = today - timedelta(days=4)
                ends_on = today + timedelta(days=9)
                status = "trial"
            elif state == "expired":
                starts_on = add_months_date(today, -4)
                ends_on = add_months_date(today, -1)
                status = "active"
            else:
                starts_on = add_months_date(today, -1)
                ends_on = add_months_date(today, 2)
                status = "suspended"

            subscription, _ = Subscription.objects.update_or_create(
                cabinet=cabinet,
                defaults={
                    "plan": plan,
                    "status": status,
                    "starts_on": starts_on,
                    "ends_on": ends_on,
                },
            )
            cabinets.append({"cabinet": cabinet, "owner": owner, "subscription": subscription, "state": state, "data": data})
        self.stdout.write(f"  {len(cabinets)} entreprises clientes créées")
        return cabinets

    def _team(self, cabinets):
        for index, entry in enumerate(cabinets):
            cabinet = entry["cabinet"]
            if index == 0:
                for username, first_name, last_name, role in [
                    ("awa", "Awa", "Coulibaly", "associe"),
                    ("souleymane", "Souleymane", "Dembélé", "collaborateur"),
                ]:
                    user, _ = User.objects.get_or_create(
                        username=username,
                        defaults={"first_name": first_name, "last_name": last_name},
                    )
                    user.first_name = first_name
                    user.last_name = last_name
                    user.set_password(DEMO_PASSWORD)
                    user.save()
                    UserProfile.objects.update_or_create(
                        user=user,
                        defaults={"cabinet": cabinet, "role": role, "phone": "+223 66 00 11 22"},
                    )
            elif index == 1:
                # Modibo est propriétaire de Ségou et n'appartient qu'à ce cabinet.
                owner = entry["owner"]
                UserProfile.objects.update_or_create(
                    user=owner,
                    defaults={"cabinet": cabinet, "role": "associe", "phone": entry["data"]["phone"]},
                )
        self.stdout.write("  Équipes de démonstration rattachées")

    def _clients(self, cabinets, emanuel):
        period = current_period()
        previous_period = self._shift_period(period, -1)
        for data in CLIENTS:
            entry = cabinets[data["cabinet"]]
            cabinet = entry["cabinet"]
            client, _ = Client.objects.update_or_create(
                cabinet=cabinet,
                name=data["name"],
                defaults={
                    "short_name": data["short_name"],
                    "legal_form": data["legal_form"],
                    "regime": data["regime"],
                    "sector": data["sector"],
                    "nif": data["nif"],
                    "rccm": data["rccm"],
                    "contact_name": data["contact_name"],
                    "phone": data["phone"],
                    "email": data["email"],
                    "address": data["address"],
                    "employees": data["employees"],
                    "started_on": data["started_on"],
                    "status": "actif",
                },
            )
            self._fill_period(client, period, data["verified"], data["received"], data["last_reminder_days"])
            # Un mois antérieur partiel pour l'historique
            self._fill_period(client, previous_period, max(data["verified"] - 2, 0), 0, None, seed_documents=False)
        self.stdout.write(f"  {len(CLIENTS)} clients PME et leurs périodes créés")

    def _shift_period(self, period, delta):
        year, month = (int(part) for part in period.split("-"))
        index = month - 1 + delta
        return f"{year + index // 12}-{index % 12 + 1:02d}"

    def _fill_period(self, client, period, verified, received, reminder_days, seed_documents=True):
        period_obj = ensure_period(client, period)
        items = list(period_obj.items.order_by("item_code"))
        codes = [item.item_code for item in items]
        for position, item in enumerate(items):
            if position < verified:
                if item.status != "verified":
                    item.status = "verified"
                    item.save(update_fields=["status"])
            elif position < verified + received:
                if item.status != "received":
                    item.status = "received"
                    item.save(update_fields=["status"])
            elif item.status != "missing":
                item.status = "missing"
                item.save(update_fields=["status"])
        if reminder_days is not None:
            period_obj.last_reminder_at = timezone.now() - timedelta(days=reminder_days)
            period_obj.notes = "Relancé par WhatsApp. Client réactif sur les pièces bancaires."
            period_obj.save(update_fields=["last_reminder_at", "notes"])
        if seed_documents and settings.MEDIA_ROOT:
            self._seed_documents(client, period_obj, codes, verified)

    def _seed_documents(self, client, period_obj, codes, verified):
        """Crée de vrais PDF d'exemple pour que la démonstration soit crédible."""
        base = Path(settings.MEDIA_ROOT) / "demo"
        base.mkdir(parents=True, exist_ok=True)
        for code in codes[: min(verified, 3)]:
            if period_obj.documents.filter(item_code=code).exists():
                continue
            item = get_item(code)
            label = item.label if item else code
            slug = item.file_slug if item else code
            filename = f"{slug}-{period_obj.period}.pdf"
            path = base / f"{client.pk}-{period_obj.period}-{code}.pdf"
            pdf = self._pdf_bytes(
                label,
                [
                    f"Pièce justificative — {label}",
                    f"Client : {client.name}",
                    f"Période : {month_label(period_obj.period)}",
                    f"Cabinet : {client.cabinet.name}",
                    "",
                    "Document de démonstration généré par Sèbèn.",
                    "À remplacer par la pièce réelle du client.",
                ],
            )
            path.write_bytes(pdf)
            document = Document(
                period=period_obj,
                item_code=code,
                original_name=filename,
                content_type="application/pdf",
                source="cabinet",
            )
            document.file.save(filename, ContentFile(pdf), save=False)
            document.size = len(pdf)
            document.save()

    @staticmethod
    def _pdf_bytes(title: str, lines: list[str]) -> bytes:
        """Fabrique un PDF minimal, sans dépendance externe."""

        def escape(value: str) -> str:
            return (
                value.replace("\\", r"\\")
                .replace("(", r"\(")
                .replace(")", r"\)")
            )

        text = ["BT", "/F1 16 Tf", "50 790 Td", f"({escape(title)}) Tj", "/F1 11 Tf", "20 TL"]
        for line in lines:
            text.append(f"T* ({escape(line)}) Tj")
        text.append("ET")
        stream = "\n".join(text).encode("latin-1", "replace")

        objects = [
            "<< /Type /Catalog /Pages 2 0 R >>",
            "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            "/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
            b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        ]
        out = bytearray(b"%PDF-1.4\n")
        offsets = []
        for number, obj in enumerate(objects, start=1):
            offsets.append(len(out))
            payload = obj if isinstance(obj, bytes) else obj.encode("latin-1")
            out += f"{number} 0 obj\n".encode() + payload + b"\nendobj\n"
        xref = len(out)
        out += f"xref\n0 {len(objects) + 1}\n".encode()
        out += b"0000000000 65535 f \n"
        for offset in offsets:
            out += f"{offset:010d} 00000 n \n".encode()
        out += (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref}\n%%EOF\n"
        ).encode()
        return bytes(out)

    def _journal(self, cabinets):
        """Quelques actions crédibles pour que le journal ne soit pas vide."""
        now = timezone.now()
        total = 0
        for entry in cabinets:
            cabinet = entry["cabinet"]
            owner = entry["owner"]
            if AuditEntry.objects.filter(cabinet=cabinet, action="Pièce vérifiée").exists():
                continue
            clients = list(cabinet.clients.filter(status="actif").order_by("name")[:3])
            if not clients:
                continue
            script = [
                (clients[0], owner, "Client ajouté", "Dossier créé depuis le cabinet"),
                (clients[0], None, "Document déposé", "Portail client — relevés bancaires"),
                (clients[0], owner, "Pièce vérifiée", "Journal des ventes — pièce conforme"),
                (clients[0], owner, "Relance WhatsApp", "Liste des pièces manquantes envoyée"),
            ]
            if len(clients) > 1:
                script.append(
                    (clients[1], owner, "Pièce vérifiée", "Relevés Mobile Money — pièce conforme")
                )
            if len(clients) > 2:
                script.append(
                    (clients[2], None, "Document déposé", "Portail client — factures d’achats")
                )
            for index, (client, actor, action, detail) in enumerate(script):
                AuditEntry.objects.create(
                    cabinet=cabinet,
                    client=client,
                    actor=actor,
                    actor_name=(actor.get_full_name() or actor.username)
                    if actor
                    else "Client (portail)",
                    action=action,
                    detail=detail,
                    created_at=now - timedelta(hours=(len(script) - index) * 4),
                )
                total += 1
        self.stdout.write(f"  {total} actions de démonstration journalisées")

    def _payments(self, cabinets, plans, emanuel):
        today = timezone.localdate()
        history = [
            (0, "orange_money", 30000, "OM-2026-0412", 40),
            (0, "moov_money", 30000, "MM-2026-0388", 10),
            (2, "especes", 15000, "REC-0091", 35),
            (3, "virement", 60000, "BNDA-2026-112", 25),
            (4, "orange_money", 15000, "OM-2026-0433", 18),
        ]
        for index, method, amount, reference, days_ago in history:
            entry = cabinets[index]
            payment, created = Payment.objects.get_or_create(
                cabinet=entry["cabinet"],
                reference=reference,
                defaults={
                    "subscription": entry["subscription"],
                    "amount_fcfa": amount,
                    "method": method,
                    "paid_on": today - timedelta(days=days_ago),
                    "period_start": entry["subscription"].starts_on,
                    "period_end": entry["subscription"].ends_on,
                    "note": "Paiement de démonstration",
                    "recorded_by": emanuel,
                },
            )
            if created:
                log_action(
                    entry["cabinet"],
                    emanuel,
                    "Paiement encaissé",
                    f"{amount} FCFA — {payment.get_method_display()} — {reference}",
                )
        self.stdout.write(f"  {Payment.objects.count()} paiements de démonstration")
