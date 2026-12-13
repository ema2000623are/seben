"""Formulaires de la console SaaS."""

from django import forms
from django.contrib.auth.models import User
from django.utils import timezone

from core.forms import StyledFormMixin
from core.models import Cabinet

from .models import Payment, Plan, PlatformSettings, Subscription


class PlanForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Plan
        fields = [
            "name", "description", "price_fcfa", "max_clients",
            "max_users", "features", "is_active", "sort_order",
        ]
        widgets = {
            "description": forms.TextInput(attrs={"placeholder": "Ex. Pour un cabinet de 2 à 5 personnes"}),
            "features": forms.Textarea(attrs={"rows": 6, "placeholder": "Une fonctionnalité par ligne"}),
            "max_clients": forms.NumberInput(attrs={"min": 0, "placeholder": "Vide = illimité"}),
            "max_users": forms.NumberInput(attrs={"min": 0, "placeholder": "Vide = illimité"}),
        }
        help_texts = {
            "features": "Une ligne par fonctionnalité affichée sur la page d’abonnement.",
            "max_clients": "Laisser vide pour ne pas limiter.",
            "max_users": "Laisser vide pour ne pas limiter.",
        }


class TenantCreateForm(StyledFormMixin, forms.Form):
    cabinet_name = forms.CharField(label="Nom de l’entreprise", max_length=160)
    city = forms.CharField(label="Ville", max_length=80, initial="Bamako")
    cabinet_phone = forms.CharField(label="Téléphone de l’entreprise", max_length=40, required=False)
    cabinet_email = forms.EmailField(label="E-mail de l’entreprise", required=False)
    address = forms.CharField(label="Adresse", max_length=240, required=False)

    owner_first_name = forms.CharField(label="Prénom du propriétaire", max_length=150)
    owner_last_name = forms.CharField(label="Nom du propriétaire", max_length=150)
    owner_username = forms.CharField(
        label="Identifiant de connexion",
        max_length=150,
        help_text="Lettres, chiffres et @/./+/-/_ uniquement.",
    )
    owner_email = forms.EmailField(label="E-mail du propriétaire", required=False)
    owner_phone = forms.CharField(label="Téléphone du propriétaire", max_length=40, required=False)

    plan = forms.ModelChoiceField(
        label="Plan",
        queryset=Plan.objects.none(),
        empty_label=None,
    )
    duration_months = forms.ChoiceField(
        label="Durée initiale",
        choices=[(1, "1 mois"), (3, "3 mois"), (6, "6 mois"), (12, "12 mois")],
        initial=1,
    )
    start_with_trial = forms.BooleanField(
        label="Démarrer par l’essai gratuit",
        required=False,
        help_text="L’essai utilise le plan choisi mais s’arrête à la date d’essai configurée.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["plan"].queryset = Plan.objects.filter(is_active=True)
        self.fields["owner_username"].widget.attrs["autocomplete"] = "off"

    def clean_owner_username(self):
        username = self.cleaned_data["owner_username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("Cet identifiant est déjà utilisé.")
        return username

    def clean_cabinet_name(self):
        name = self.cleaned_data["cabinet_name"].strip()
        if Cabinet.objects.filter(name__iexact=name).exists():
            raise forms.ValidationError("Une entreprise porte déjà ce nom.")
        return name

    def cabinet_data(self):
        data = self.cleaned_data
        return {
            "name": data["cabinet_name"],
            "city": data["city"],
            "phone": data["cabinet_phone"],
            "email": data["cabinet_email"],
            "address": data["address"],
        }

    def owner_data(self):
        data = self.cleaned_data
        return {
            "first_name": data["owner_first_name"],
            "last_name": data["owner_last_name"],
            "username": data["owner_username"],
            "email": data["owner_email"],
            "phone": data["owner_phone"],
        }


class TenantEditForm(StyledFormMixin, forms.Form):
    cabinet_name = forms.CharField(label="Nom de l’entreprise", max_length=160)
    city = forms.CharField(label="Ville", max_length=80)
    cabinet_phone = forms.CharField(label="Téléphone de l’entreprise", max_length=40, required=False)
    cabinet_email = forms.EmailField(label="E-mail de l’entreprise", required=False)
    address = forms.CharField(label="Adresse", max_length=240, required=False)

    owner_first_name = forms.CharField(label="Prénom du propriétaire", max_length=150)
    owner_last_name = forms.CharField(label="Nom du propriétaire", max_length=150)
    owner_username = forms.CharField(label="Identifiant", max_length=150)
    owner_email = forms.EmailField(label="E-mail du propriétaire", required=False)
    owner_phone = forms.CharField(label="Téléphone du propriétaire", max_length=40, required=False)

    def __init__(self, *args, cabinet, owner=None, **kwargs):
        self.cabinet = cabinet
        self.owner = owner
        initial = kwargs.pop("initial", {})
        initial.update(
            {
                "cabinet_name": cabinet.name,
                "city": cabinet.city,
                "cabinet_phone": cabinet.phone,
                "cabinet_email": cabinet.email,
                "address": cabinet.address,
                "owner_first_name": owner.first_name if owner else "",
                "owner_last_name": owner.last_name if owner else "",
                "owner_username": owner.username if owner else "",
                "owner_email": owner.email if owner else "",
                "owner_phone": getattr(getattr(owner, "profile", None), "phone", "") if owner else "",
            }
        )
        kwargs["initial"] = initial
        super().__init__(*args, **kwargs)

    def clean_cabinet_name(self):
        name = self.cleaned_data["cabinet_name"].strip()
        query = Cabinet.objects.filter(name__iexact=name).exclude(pk=self.cabinet.pk)
        if query.exists():
            raise forms.ValidationError("Une entreprise porte déjà ce nom.")
        return name

    def clean_owner_username(self):
        username = self.cleaned_data["owner_username"].strip()
        query = User.objects.filter(username__iexact=username)
        if self.owner:
            query = query.exclude(pk=self.owner.pk)
        if query.exists():
            raise forms.ValidationError("Cet identifiant est déjà utilisé.")
        return username


class SubscriptionActionForm(StyledFormMixin, forms.Form):
    plan = forms.ModelChoiceField(label="Plan", queryset=Plan.objects.none(), empty_label=None)
    months = forms.IntegerField(label="Prolonger de (mois)", min_value=0, max_value=36, initial=1)
    status = forms.ChoiceField(
        label="Statut de l’abonnement",
        choices=[
            ("active", "Actif"),
            ("suspended", "Suspendu"),
            ("cancelled", "Résilié"),
        ],
        initial="active",
    )
    amount_fcfa = forms.IntegerField(
        label="Montant encaissé (FCFA)",
        min_value=0,
        required=False,
        initial=0,
        help_text="0 = aucun paiement enregistré. Le paiement est lié à cette opération.",
    )
    method = forms.ChoiceField(label="Moyen de paiement", choices=Payment.METHOD_CHOICES, initial="orange_money")
    reference = forms.CharField(label="Référence", max_length=120, required=False, help_text="Numéro de transaction Mobile Money, bordereau…")
    note = forms.CharField(label="Note", max_length=240, required=False, widget=forms.TextInput())

    def __init__(self, *args, subscription, **kwargs):
        self.subscription = subscription
        super().__init__(*args, **kwargs)
        self.fields["plan"].queryset = Plan.objects.filter(is_active=True) | Plan.objects.filter(pk=subscription.plan_id)
        self.fields["plan"].initial = subscription.plan
        self.fields["status"].initial = subscription.status if subscription.status in ("active", "suspended", "cancelled") else "active"


class PaymentForm(StyledFormMixin, forms.Form):
    amount_fcfa = forms.IntegerField(label="Montant (FCFA)", min_value=1)
    method = forms.ChoiceField(label="Moyen de paiement", choices=Payment.METHOD_CHOICES, initial="orange_money")
    reference = forms.CharField(label="Référence", max_length=120, required=False)
    paid_on = forms.DateField(
        label="Date du paiement",
        initial=timezone.localdate,
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    note = forms.CharField(label="Note", max_length=240, required=False)


class PlatformSettingsForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = PlatformSettings
        fields = ["product_name", "support_email", "support_phone", "trial_days", "invoice_footer"]
        widgets = {
            "product_name": forms.TextInput(attrs={"placeholder": "Sèbèn"}),
            "support_phone": forms.TextInput(attrs={"placeholder": "+223 76 00 00 00"}),
            "invoice_footer": forms.TextInput(),
        }
        help_texts = {
            "trial_days": "Utilisé à la création d’un nouvel espace en mode essai.",
            "invoice_footer": "Affiché sur la page d’abonnement et les reçus.",
        }
