"""
Référentiel métier de Sèbèn.

Tout ce qui décrit « ce qu'on demande à un client » vit ici :
- la liste des pièces à collecter ;
- les régimes fiscaux ;
- les statuts de collecte ;
- les secteurs et formes juridiques.

Ce fichier ne dépend pas de Django : il peut être testé et modifié seul.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ChecklistItem:
    """Une pièce demandée au client."""

    code: str
    label: str
    hint: str
    icon: str
    file_slug: str
    regimes: tuple[str, ...] = ("reel", "synthetique")


CHECKLIST: tuple[ChecklistItem, ...] = (
    ChecklistItem(
        code="ventes",
        label="Journal des ventes",
        hint="Factures normalisées, tickets Z, exports de caisse",
        icon="receipt",
        file_slug="journal-ventes",
    ),
    ChecklistItem(
        code="achats",
        label="Factures d’achats",
        hint="Fournisseurs, dépenses, petits achats",
        icon="cart",
        file_slug="factures-achats",
    ),
    ChecklistItem(
        code="banque",
        label="Relevés bancaires",
        hint="Compte bancaire, chéquiers, virements",
        icon="bank",
        file_slug="releve-bancaire",
    ),
    ChecklistItem(
        code="mobile",
        label="Relevés Mobile Money",
        hint="Orange Money, Moov Money, relevés marchands",
        icon="phone",
        file_slug="releve-mobile-money",
    ),
    ChecklistItem(
        code="paie",
        label="Paie et social",
        hint="Bulletins, état INPS/AMO, ITS",
        icon="users",
        file_slug="bulletins-paie",
        regimes=("reel",),
    ),
    ChecklistItem(
        code="impots",
        label="Impôts et quittances",
        hint="TVA, ITS, quitus, reçus e-Impôt",
        icon="file",
        file_slug="quittances-impots",
    ),
    ChecklistItem(
        code="stock",
        label="Inventaire de stock",
        hint="Comptage de fin de période",
        icon="box",
        file_slug="inventaire-stock",
        regimes=("reel",),
    ),
    ChecklistItem(
        code="autres",
        label="Autres pièces",
        hint="Contrats, immobilisations, notes de frais",
        icon="archive",
        file_slug="autres-pieces",
    ),
)

ITEMS_BY_CODE = {item.code: item for item in CHECKLIST}
ITEM_CODES = tuple(item.code for item in CHECKLIST)

REGIME_CHOICES = (
    ("reel", "Bénéfice réel"),
    ("synthetique", "Impôt synthétique"),
)

REGIME_META = {
    "reel": {"label": "Bénéfice réel", "short": "Réel", "tone": "green"},
    "synthetique": {"label": "Impôt synthétique", "short": "Synthétique", "tone": "gold"},
}

STATUS_CHOICES = (
    ("missing", "Manquant"),
    ("received", "Reçu"),
    ("verified", "Vérifié"),
)

STATUS_META = {
    "missing": {"label": "Manquant", "icon": "alert", "tone": "danger"},
    "received": {"label": "Reçu", "icon": "clock", "tone": "amber"},
    "verified": {"label": "Vérifié", "icon": "check", "tone": "green"},
}

CLIENT_STATUS_CHOICES = (
    ("actif", "Actif"),
    ("archive", "Archivé"),
)

SECTORS = (
    "Commerce",
    "Services",
    "Services numériques",
    "Industrie",
    "BTP",
    "Santé",
    "Pharmacie",
    "Éducation",
    "Agriculture",
    "Agro-alimentaire",
    "Coton",
    "Élevage",
    "Transport",
    "Restauration",
    "Hôtellerie",
    "Textile",
    "Artisanat",
    "Garage",
    "Mines",
    "ONG",
    "Autre",
)
SECTOR_CHOICES = tuple((sector, sector) for sector in SECTORS)

LEGAL_FORMS = (
    "SARL",
    "SA",
    "SAS",
    "SUARL",
    "EI",
    "ETS",
    "Coopérative",
    "Association",
    "GIE",
    "Autre",
)
LEGAL_FORM_CHOICES = tuple((form, form) for form in LEGAL_FORMS)

ROLE_CHOICES = (
    ("associe", "Associé"),
    ("collaborateur", "Collaborateur"),
    ("assistant", "Assistant"),
    ("lecteur", "Lecteur"),
)

# Obligations suivies par le calendrier. Le libellé est indicatif :
# les jours sont paramétrables dans le cabinet.
DEADLINE_TYPES = {
    "tva": {"label": "TVA", "icon": "receipt", "item_code": "impots"},
    "its": {"label": "ITS", "icon": "users", "item_code": "impots"},
    "inps": {"label": "INPS", "icon": "shield", "item_code": "paie"},
    "dsf": {"label": "DSF", "icon": "file", "item_code": "impots"},
}


def items_for(regime: str) -> tuple[ChecklistItem, ...]:
    """Pièces applicables à un régime fiscal donné."""
    return tuple(item for item in CHECKLIST if regime in item.regimes)


def get_item(code: str) -> ChecklistItem | None:
    return ITEMS_BY_CODE.get(code)


def regime_label(code: str) -> str:
    return REGIME_META.get(code, {}).get("label", code)


def status_label(code: str) -> str:
    return STATUS_META.get(code, {}).get("label", code)
