"""Formulaires de Sèbèn, avec un rendu homogène côté templates."""

from pathlib import Path

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError

from .checklist import ROLE_CHOICES
from .models import Cabinet, Client

ALLOWED_EXTENSIONS = {
    ".pdf", ".jpg", ".jpeg", ".png", ".webp",
    ".xlsx", ".xls", ".csv", ".doc", ".docx",
}
MAX_UPLOAD_SIZE = 10 * 1024 * 1024  # 10 Mo


class StyledFormMixin:
    """Ajoute les classes CSS sans les répéter dans chaque widget."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault("class", "checkbox-input")
            elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
                widget.attrs.setdefault("class", "field-input field-select")
            elif isinstance(widget, forms.Textarea):
                widget.attrs.setdefault("class", "field-input field-textarea")
            else:
                widget.attrs.setdefault("class", "field-input")


class ClientForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Client
        fields = [
            "name", "short_name", "legal_form", "regime", "sector",
            "nif", "rccm", "contact_name", "phone", "email", "address",
            "employees", "started_on", "status", "portal_enabled", "notes",
        ]
        widgets = {
            "started_on": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 4, "placeholder": "Contraintes, particularités, historique…"}),
            "name": forms.TextInput(attrs={"placeholder": "Ex. Sahel Distribution SARL"}),
            "short_name": forms.TextInput(attrs={"placeholder": "Ex. Sahel Distribution"}),
            "nif": forms.TextInput(attrs={"placeholder": "Ex. 012345678 X"}),
            "rccm": forms.TextInput(attrs={"placeholder": "Ex. MA.BKO.2019.B.1234"}),
            "phone": forms.TextInput(attrs={"placeholder": "+223 76 00 00 00"}),
            "contact_name": forms.TextInput(attrs={"placeholder": "Ex. Aïssata Traoré"}),
            "address": forms.TextInput(attrs={"placeholder": "Quartier, ville"}),
        }
        help_texts = {
            "short_name": "Utilisé dans les listes et les messages.",
            "nif": "Numéro d’identification fiscale, si le client l’a communiqué.",
            "portal_enabled": "Permet au client de déposer ses pièces via un lien privé.",
            "employees": "Sert à déterminer les obligations INPS et ITS.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["started_on"].input_formats = ["%Y-%m-%d"]
        self.fields["name"].widget.attrs["autofocus"] = True


class CabinetForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Cabinet
        fields = ["name", "city", "phone", "email", "address", "footer_note"]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Ex. Cabinet Sahel Conseil"}),
            "city": forms.TextInput(attrs={"placeholder": "Bamako"}),
            "phone": forms.TextInput(attrs={"placeholder": "+223 20 00 00 00"}),
            "email": forms.EmailInput(attrs={"placeholder": "contact@cabinet.ml"}),
            "address": forms.TextInput(attrs={"placeholder": "Quartier, ville"}),
            "footer_note": forms.TextInput(attrs={"placeholder": "Mention imprimée sur les états"}),
        }


class DeadlineForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Cabinet
        fields = ["tva_day", "its_day", "inps_day", "dsf_day", "dsf_month"]
        widgets = {
            "tva_day": forms.NumberInput(attrs={"min": 1, "max": 31}),
            "its_day": forms.NumberInput(attrs={"min": 1, "max": 31}),
            "inps_day": forms.NumberInput(attrs={"min": 1, "max": 31}),
            "dsf_day": forms.NumberInput(attrs={"min": 1, "max": 31}),
            "dsf_month": forms.NumberInput(attrs={"min": 1, "max": 12}),
        }
        help_texts = {
            "tva_day": "Jour du mois suivant l’activité.",
            "its_day": "Jour du mois suivant l’activité.",
            "inps_day": "Jour du mois suivant l’activité ou le trimestre.",
            "dsf_day": "Jour de dépôt de la DSF.",
            "dsf_month": "Mois de dépôt (4 = avril).",
        }


class ProfileForm(StyledFormMixin, forms.Form):
    first_name = forms.CharField(label="Prénom", max_length=150)
    last_name = forms.CharField(label="Nom", max_length=150)
    email = forms.EmailField(label="E-mail", required=False)
    phone = forms.CharField(label="Téléphone", max_length=40, required=False)
    role = forms.ChoiceField(label="Rôle", choices=ROLE_CHOICES)


class SetupForm(StyledFormMixin, forms.Form):
    name = forms.CharField(label="Nom du cabinet", max_length=160)
    city = forms.CharField(label="Ville", max_length=80, initial="Bamako")
    phone = forms.CharField(label="Téléphone", max_length=40, required=False)
    email = forms.EmailField(label="E-mail", required=False)


class UploadForm(StyledFormMixin, forms.Form):
    file = forms.FileField(
        label="Fichier",
        widget=forms.FileInput(
            attrs={
                "class": "file-input",
                "accept": ",".join(sorted(ALLOWED_EXTENSIONS)),
            }
        ),
    )

    def clean_file(self):
        uploaded = self.cleaned_data["file"]
        extension = Path(uploaded.name).suffix.lower()
        if extension not in ALLOWED_EXTENSIONS:
            raise ValidationError(
                "Format non accepté. Utilisez PDF, image, Excel, CSV ou Word."
            )
        if uploaded.size > MAX_UPLOAD_SIZE:
            raise ValidationError("Fichier trop lourd : 10 Mo maximum.")
        return uploaded


class NotesForm(StyledFormMixin, forms.Form):
    notes = forms.CharField(
        label="Notes de période",
        required=False,
        widget=forms.Textarea(attrs={"rows": 4, "placeholder": "Point de blocage, pièce contestée, information utile…"}),
    )


class LoginForm(StyledFormMixin, AuthenticationForm):
    username = forms.CharField(label="Identifiant", widget=forms.TextInput(attrs={"autofocus": True, "autocomplete": "username"}))
    password = forms.CharField(label="Mot de passe", strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}))
