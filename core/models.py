"""
Modèles de Sèbèn.

Architecture volontairement simple mais extensible :
- Cabinet : le tenant (une société de comptabilité) ;
- UserProfile : relie un utilisateur Django à un cabinet et à un rôle ;
- Client : une PME suivie par le cabinet ;
- CompliancePeriod : un mois de collecte pour un client ;
- ItemStatus : l'état d'une pièce pour ce mois ;
- Document : le fichier déposé (par le cabinet ou par le client) ;
- AuditEntry : le journal des actions, pour la traçabilité.
"""

import uuid
from pathlib import Path

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone

from .checklist import (
    CLIENT_STATUS_CHOICES,
    LEGAL_FORM_CHOICES,
    REGIME_CHOICES,
    ROLE_CHOICES,
    SECTOR_CHOICES,
    STATUS_CHOICES,
)

PERIOD_VALIDATOR = RegexValidator(
    regex=r"^\d{4}-(0[1-9]|1[0-2])$",
    message="La période doit être au format AAAA-MM, par exemple 2026-05.",
)


def document_upload_to(instance, filename):
    """Range les fichiers par cabinet, client, période et pièce."""
    extension = Path(filename).suffix.lower() or ".bin"
    period = instance.period
    return (
        f"cabinets/{period.client.cabinet_id}/clients/{period.client_id}/"
        f"{period.period}/{instance.item_code}-{uuid.uuid4().hex[:8]}{extension}"
    )


class Cabinet(models.Model):
    name = models.CharField("Nom du cabinet", max_length=160)
    city = models.CharField("Ville", max_length=80, default="Bamako")
    phone = models.CharField("Téléphone", max_length=40, blank=True)
    email = models.EmailField("E-mail", blank=True)
    address = models.CharField("Adresse", max_length=240, blank=True)
    footer_note = models.CharField(
        "Mention de bas de page",
        max_length=240,
        blank=True,
        default="Document de travail interne — à vérifier auprès de la DGI et de l’INPS.",
    )
    tva_day = models.PositiveSmallIntegerField("Jour de la TVA", default=15, validators=[MinValueValidator(1), MaxValueValidator(31)])
    its_day = models.PositiveSmallIntegerField("Jour de l’ITS", default=15, validators=[MinValueValidator(1), MaxValueValidator(31)])
    inps_day = models.PositiveSmallIntegerField("Jour de l’INPS", default=15, validators=[MinValueValidator(1), MaxValueValidator(31)])
    dsf_day = models.PositiveSmallIntegerField("Jour de la DSF", default=30, validators=[MinValueValidator(1), MaxValueValidator(31)])
    dsf_month = models.PositiveSmallIntegerField("Mois de la DSF", default=4, validators=[MinValueValidator(1), MaxValueValidator(12)])
    demo = models.BooleanField("Données de démonstration", default=False)
    created_at = models.DateTimeField("Créé le", default=timezone.now)

    class Meta:
        verbose_name = "cabinet"
        verbose_name_plural = "cabinets"
        ordering = ["name"]

    def __str__(self):
        return self.name


class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
        verbose_name="utilisateur",
    )
    cabinet = models.ForeignKey(
        Cabinet,
        on_delete=models.CASCADE,
        related_name="members",
        verbose_name="cabinet",
        null=True,
        blank=True,
    )
    role = models.CharField("Rôle", max_length=20, choices=ROLE_CHOICES, default="collaborateur")
    phone = models.CharField("Téléphone", max_length=40, blank=True)

    class Meta:
        verbose_name = "profil utilisateur"
        verbose_name_plural = "profils utilisateurs"

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} — {self.get_role_display()}"

    def display_name(self):
        return self.user.get_full_name() or self.user.username


class Client(models.Model):
    cabinet = models.ForeignKey(Cabinet, on_delete=models.CASCADE, related_name="clients", verbose_name="cabinet")
    name = models.CharField("Raison sociale", max_length=180)
    short_name = models.CharField("Nom court", max_length=80, blank=True)
    legal_form = models.CharField("Forme juridique", max_length=30, choices=LEGAL_FORM_CHOICES, default="SARL")
    regime = models.CharField("Régime fiscal", max_length=20, choices=REGIME_CHOICES, default="reel")
    sector = models.CharField("Secteur", max_length=40, choices=SECTOR_CHOICES, default="Commerce")
    nif = models.CharField("NIF", max_length=40, blank=True)
    rccm = models.CharField("RCCM", max_length=60, blank=True)
    contact_name = models.CharField("Contact", max_length=120, blank=True)
    phone = models.CharField("Téléphone", max_length=40, blank=True)
    email = models.EmailField("E-mail", blank=True)
    address = models.CharField("Adresse", max_length=240, blank=True)
    employees = models.PositiveIntegerField("Salariés", default=0)
    started_on = models.DateField("Client depuis", null=True, blank=True)
    status = models.CharField("Statut", max_length=20, choices=CLIENT_STATUS_CHOICES, default="actif")
    notes = models.TextField("Notes internes", blank=True)
    portal_enabled = models.BooleanField("Portail client activé", default=True)
    access_token = models.UUIDField("Jeton du portail", default=uuid.uuid4, unique=True, editable=False)
    created_at = models.DateTimeField("Créé le", default=timezone.now)
    updated_at = models.DateTimeField("Modifié le", auto_now=True)

    class Meta:
        verbose_name = "client"
        verbose_name_plural = "clients"
        ordering = ["name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("client_detail", args=[self.pk])

    @property
    def display_name(self):
        return self.short_name or self.name

    def portal_path(self):
        return reverse("portal", args=[self.access_token])

    @property
    def wa_phone(self):
        digits = "".join(ch for ch in (self.phone or "") if ch.isdigit())
        if digits.startswith("00223"):
            digits = digits[2:]
        if len(digits) == 8:
            digits = "223" + digits
        return digits

    @property
    def is_active(self):
        return self.status == "actif"


class CompliancePeriod(models.Model):
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="periods", verbose_name="client")
    period = models.CharField("Période", max_length=7, validators=[PERIOD_VALIDATOR])
    notes = models.TextField("Notes de période", blank=True)
    last_reminder_at = models.DateTimeField("Dernière relance", null=True, blank=True)
    updated_at = models.DateTimeField("Mise à jour", default=timezone.now)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Modifié par",
    )

    class Meta:
        verbose_name = "période de conformité"
        verbose_name_plural = "périodes de conformité"
        ordering = ["-period"]
        constraints = [
            models.UniqueConstraint(fields=["client", "period"], name="unique_client_period"),
        ]

    def __str__(self):
        return f"{self.client} — {self.period}"


class ItemStatus(models.Model):
    period = models.ForeignKey(
        CompliancePeriod,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="période",
    )
    item_code = models.CharField("Pièce", max_length=32)
    status = models.CharField("Statut", max_length=20, choices=STATUS_CHOICES, default="missing")
    updated_at = models.DateTimeField("Mise à jour", default=timezone.now)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Modifié par",
    )

    class Meta:
        verbose_name = "statut de pièce"
        verbose_name_plural = "statuts de pièces"
        ordering = ["item_code"]
        constraints = [
            models.UniqueConstraint(fields=["period", "item_code"], name="unique_period_item"),
        ]

    def __str__(self):
        return f"{self.period} — {self.item_code} : {self.get_status_display()}"


class Document(models.Model):
    SOURCE_CHOICES = (
        ("cabinet", "Cabinet"),
        ("client", "Client"),
    )

    period = models.ForeignKey(
        CompliancePeriod,
        on_delete=models.CASCADE,
        related_name="documents",
        verbose_name="période",
    )
    item_code = models.CharField("Pièce", max_length=32)
    file = models.FileField("Fichier", upload_to=document_upload_to)
    original_name = models.CharField("Nom d’origine", max_length=240)
    content_type = models.CharField("Type MIME", max_length=120, blank=True)
    size = models.PositiveBigIntegerField("Taille", default=0)
    source = models.CharField("Déposé par", max_length=20, choices=SOURCE_CHOICES, default="cabinet")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Déposé par",
    )
    uploaded_at = models.DateTimeField("Déposé le", default=timezone.now)

    class Meta:
        verbose_name = "document"
        verbose_name_plural = "documents"
        ordering = ["-uploaded_at"]

    def __str__(self):
        return self.original_name

    @property
    def client(self):
        return self.period.client

    @property
    def extension(self):
        return Path(self.original_name).suffix.lower().lstrip(".") or "fichier"


class AuditEntry(models.Model):
    cabinet = models.ForeignKey(Cabinet, on_delete=models.CASCADE, related_name="audit_entries", verbose_name="cabinet")
    client = models.ForeignKey(
        Client,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_entries",
        verbose_name="client",
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="auteur",
    )
    actor_name = models.CharField("Nom de l’auteur", max_length=120, blank=True)
    action = models.CharField("Action", max_length=80)
    detail = models.CharField("Détail", max_length=300, blank=True)
    created_at = models.DateTimeField("Date", default=timezone.now)

    class Meta:
        verbose_name = "entrée du journal"
        verbose_name_plural = "journal d’audit"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["cabinet", "-created_at"]),
            models.Index(fields=["client", "-created_at"]),
        ]

    def __str__(self):
        return f"{self.created_at:%d/%m/%Y %H:%M} — {self.action}"
