"""
Modèles de la couche SaaS.

Le cabinet (core.Cabinet) est le tenant. Ici vivent :
- les plans commerciaux ;
- l'abonnement d'un cabinet ;
- les paiements encaissés ;
- les paramètres de la plateforme.

La logique de dates et de limites est dans saas/services.py.
"""

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

from core.models import Cabinet


class Plan(models.Model):
    name = models.CharField("Nom du plan", max_length=80, unique=True)
    code = models.SlugField("Code", max_length=80, unique=True, blank=True)
    description = models.CharField("Description", max_length=200, blank=True)
    price_fcfa = models.PositiveIntegerField("Prix mensuel (FCFA)", default=0)
    max_clients = models.PositiveIntegerField(
        "Clients inclus",
        null=True,
        blank=True,
        help_text="Laisser vide pour illimité.",
    )
    max_users = models.PositiveIntegerField(
        "Utilisateurs inclus",
        null=True,
        blank=True,
        help_text="Laisser vide pour illimité.",
    )
    features = models.TextField(
        "Fonctionnalités",
        blank=True,
        help_text="Une fonctionnalité par ligne.",
    )
    is_active = models.BooleanField("Plan proposé", default=True)
    sort_order = models.PositiveSmallIntegerField("Ordre", default=0)
    created_at = models.DateTimeField("Créé le", default=timezone.now)

    class Meta:
        verbose_name = "plan"
        verbose_name_plural = "plans"
        ordering = ["sort_order", "price_fcfa", "name"]

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = slugify(self.name)[:80]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    @property
    def feature_list(self):
        return [line.strip() for line in self.features.splitlines() if line.strip()]

    @property
    def clients_label(self):
        return "Illimité" if self.max_clients is None else str(self.max_clients)

    @property
    def users_label(self):
        return "Illimité" if self.max_users is None else str(self.max_users)


class Subscription(models.Model):
    STATUS_CHOICES = (
        ("trial", "Essai"),
        ("active", "Actif"),
        ("suspended", "Suspendu"),
        ("cancelled", "Résilié"),
    )

    cabinet = models.OneToOneField(
        Cabinet,
        on_delete=models.CASCADE,
        related_name="subscription",
        verbose_name="cabinet",
    )
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="subscriptions", verbose_name="plan")
    status = models.CharField("Statut", max_length=20, choices=STATUS_CHOICES, default="trial")
    starts_on = models.DateField("Début", default=timezone.localdate)
    ends_on = models.DateField("Fin", default=timezone.localdate)
    created_at = models.DateTimeField("Créé le", default=timezone.now)
    updated_at = models.DateTimeField("Mis à jour le", auto_now=True)

    class Meta:
        verbose_name = "abonnement"
        verbose_name_plural = "abonnements"

    def __str__(self):
        return f"{self.cabinet} — {self.plan}"

    @property
    def effective_status(self):
        """Statut réel : un abonnement actif dépassé devient expiré."""
        if self.status in ("active", "trial") and self.ends_on < timezone.localdate():
            return "expired"
        return self.status

    @property
    def effective_status_label(self):
        return {
            "trial": "Essai",
            "active": "Actif",
            "suspended": "Suspendu",
            "cancelled": "Résilié",
            "expired": "Expiré",
        }.get(self.effective_status, self.effective_status)

    @property
    def is_access_allowed(self):
        return self.effective_status in ("active", "trial")

    @property
    def days_left(self):
        return (self.ends_on - timezone.localdate()).days

    @property
    def max_clients(self):
        return self.plan.max_clients

    @property
    def max_users(self):
        return self.plan.max_users

    def clients_used(self):
        return self.cabinet.clients.filter(status="actif").count()

    def users_used(self):
        return self.cabinet.members.count()

    def can_add_client(self):
        return self.max_clients is None or self.clients_used() < self.max_clients

    def can_add_user(self):
        return self.max_users is None or self.users_used() < self.max_users

    def clients_usage_pct(self):
        if not self.max_clients:
            return 0
        return min(100, round(self.clients_used() * 100 / self.max_clients))

    def users_usage_pct(self):
        if not self.max_users:
            return 0
        return min(100, round(self.users_used() * 100 / self.max_users))


class Payment(models.Model):
    METHOD_CHOICES = (
        ("orange_money", "Orange Money"),
        ("moov_money", "Moov Money"),
        ("virement", "Virement bancaire"),
        ("especes", "Espèces"),
        ("autre", "Autre"),
    )

    cabinet = models.ForeignKey(Cabinet, on_delete=models.CASCADE, related_name="payments", verbose_name="cabinet")
    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payments",
        verbose_name="abonnement",
    )
    amount_fcfa = models.PositiveIntegerField("Montant (FCFA)")
    method = models.CharField("Moyen de paiement", max_length=20, choices=METHOD_CHOICES, default="orange_money")
    reference = models.CharField("Référence", max_length=120, blank=True)
    paid_on = models.DateField("Payé le", default=timezone.localdate)
    period_start = models.DateField("Début de période", null=True, blank=True)
    period_end = models.DateField("Fin de période", null=True, blank=True)
    note = models.CharField("Note", max_length=240, blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Enregistré par",
    )
    created_at = models.DateTimeField("Créé le", default=timezone.now)

    class Meta:
        verbose_name = "paiement"
        verbose_name_plural = "paiements"
        ordering = ["-paid_on", "-created_at"]

    def __str__(self):
        return f"{self.cabinet} — {self.amount_fcfa} FCFA"


class PlatformSettings(models.Model):
    """Paramètres uniques de la plateforme (support, essai, marque)."""

    product_name = models.CharField("Nom du produit", max_length=80, default="Sèbèn")
    support_email = models.EmailField("E-mail de support", blank=True)
    support_phone = models.CharField("Téléphone / WhatsApp du support", max_length=40, blank=True)
    trial_days = models.PositiveSmallIntegerField("Durée de l’essai (jours)", default=14)
    invoice_footer = models.CharField(
        "Mention des reçus",
        max_length=240,
        blank=True,
        default="Merci pour votre confiance. Conservez ce reçu.",
    )
    updated_at = models.DateTimeField("Mis à jour le", auto_now=True)

    class Meta:
        verbose_name = "paramètres de la plateforme"
        verbose_name_plural = "paramètres de la plateforme"

    def __str__(self):
        return self.product_name

    @classmethod
    def load(cls):
        return cls.objects.get_or_create(pk=1)[0]

    @property
    def wa_phone(self):
        digits = "".join(ch for ch in (self.support_phone or "") if ch.isdigit())
        if digits.startswith("00223"):
            digits = digits[2:]
        if len(digits) == 8:
            digits = "223" + digits
        return digits
