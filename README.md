# Sèbèn

**Plateforme SaaS de conformité comptable pour les cabinets maliens et leurs PME.**

Sèbèn relie un cabinet comptable à ses clients : collecte des pièces justificatives,
suivi des échéances TVA / ITS / INPS / DSF, relances WhatsApp pré-rédigées,
portail de dépôt sans compte pour le client et journal d'audit complet.

Le cabinet est le client payant. Chaque entreprise cliente dispose d'un espace
strictement cloisonné, et seul le **super administrateur de la plateforme** accorde
les abonnements, les prolongations et les encaissements.

> **Contexte et justification du produit :** l'étude de marché malienne qui a guidé les choix
> fonctionnels et tarifaires est disponible dans
> [`docs/ETUDE-BESOINS-LOGICIELS-MALI.md`](docs/ETUDE-BESOINS-LOGICIELS-MALI.md).
>
> **Reprendre le projet après une pause :** commandes de redémarrage, récupération des accès et
> pièges courants dans [`docs/REPRISE-DU-PROJET.md`](docs/REPRISE-DU-PROJET.md).

---

## 1. Ce que fait le prototype

### Espace cabinet (`/`)

| Fonction | Détail |
|---|---|
| Tableau de bord | Progression des pièces, clients à relancer, échéances proches, activité récente |
| Clients | Création, modification, archivage, recherche par nom / NIF / téléphone |
| Collecte des pièces | 8 types de pièces adaptés au régime réel ou synthétique, statuts Manquant / Reçu / Vérifié |
| Documents | Dépôt par le cabinet, téléchargement protégé, suppression avec confirmation |
| Échéances | TVA, ITS, INPS et DSF calculées selon les paramètres du cabinet |
| Relance WhatsApp | Message pré-rempli avec les pièces manquantes et le lien du portail |
| Portail client | Lien privé par UUID, dépôt sans compte, CSRF et validation des fichiers |
| Journal d'audit | Qui a déposé, vérifié, supprimé, relancé ou modifié quoi |
| Abonnement | Plan, dates, limites, paiements, contact du support |
| Exports | CSV des clients, sauvegarde JSON des métadonnées |

### Console plateforme (`/plateforme/`)

| Fonction | Détail |
|---|---|
| Tableau de bord SaaS | Revenu récurrent, entreprises actives, renouvellements, impayés, activité globale |
| Entreprises | Création d'un espace complet (cabinet + propriétaire + abonnement) |
| Fiche entreprise | Usage des limites, paiements, équipe, audit, mode support |
| Abonnements | Prolongation, changement de plan, suspension, réactivation, encaissement |
| Plans | Essentiel, Pro, Cabinet+, limites et fonctionnalités |
| Paiements | Enregistrement Mobile Money, virement, espèces, avec référence |
| Journal global | Toutes les actions de toutes les entreprises |
| Paramètres | Nom du produit, support, durée de l'essai |

### Contrôle d'accès

- `Cabinet` est le tenant : chaque requête vérifie le cabinet de l'utilisateur.
- Le middleware SaaS bloque l'espace si l'abonnement est **expiré, suspendu, résilié ou absent**.
- La page `/abonnement/` reste accessible pour expliquer le blocage.
- Le super administrateur est exempté et peut ouvrir un espace en **mode support**.
- Le mode support est journalisé : « Accès support — ouverture de l'espace… ».
- Un utilisateur ne peut jamais ouvrir un client, un document ou une période d'un autre cabinet.

---

## 2. Comptes de démonstration

Après `python manage.py seed_demo` :

| Compte | Mot de passe | Rôle |
|---|---|---|
| `emanuel` | `seben2026` | Super administrateur de la plateforme |
| `fanta` | `seben2026` | Propriétaire du cabinet Fanta Diarra Conseil (Bamako) |
| `modibo` | `seben2026` | Propriétaire de Sahel Expertise Comptable (Ségou) |
| `awa`, `souleymane` | `seben2026` | Équipe du cabinet Fanta |

Autres entreprises de démonstration :

- **Bamako Audit & Conseil** : abonnement expiré (accès bloqué).
- **Office Comptable de Sikasso** : abonnement suspendu.
- **Mopti Gestion SARL** : abonnement actif.

> Ces mots de passe sont publics et volontairement simples. Ils doivent être changés
> avant tout déploiement réel.

---

## 3. Installation

### Prérequis

- Python 3.12 ou plus récent (testé avec Python 3.14.4)
- Django 6.0.6
- Aucune base externe : SQLite suffit pour le prototype

### Windows (PowerShell)

```powershell
cd seben
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

### Linux / macOS

```bash
cd seben
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Ouvrir ensuite :

- Espace cabinet : <http://127.0.0.1:8000/>
- Console plateforme : <http://127.0.0.1:8000/plateforme/>
- Admin Django : <http://127.0.0.1:8000/admin/>

### Réinitialiser la démonstration

```bash
python manage.py seed_demo --reset
```

La commande supprime uniquement les cabinets marqués `demo=True`, puis recrée
les plans, les entreprises, les clients, les périodes, les documents et les paiements.

Les pièces de démonstration sont de vrais PDF générés sans dépendance externe
(`media/demo/`), avec des noms crédibles : `journal-ventes-2026-12.pdf`,
`releve-bancaire-2026-12.pdf`, etc. `--reset` nettoie aussi ce dossier.

---

## 4. Tests

```bash
python manage.py check
python manage.py test
```

La suite couvre **47 tests** :

- rendu des pages cabinet et plateforme ;
- création, modification, archivage d'un client ;
- statuts de pièces, notes, relances ;
- dépôt cabinet et dépôt anonyme via le portail ;
- rejet des extensions dangereuses ;
- isolation entre cabinets (404 sur un objet étranger) ;
- blocage d'un abonnement expiré ou suspendu ;
- accès super administrateur et mode support ;
- création d'entreprise, prolongation, paiement, changement de plan ;
- limites de clients et calcul des pourcentages d'usage ;
- calcul des dates de fin de mois.

---

## 5. Architecture

```
seben/
├── config/                  # réglages, URLs racine, WSGI
├── core/                    # métier cabinet et portail client
│   ├── checklist.py         # pièces, régimes, secteurs, rôles, échéances
│   ├── periods.py           # périodes AAAA-MM, libellés français
│   ├── models.py            # Cabinet, UserProfile, Client, CompliancePeriod,
│   │                        # ItemStatus, Document, AuditEntry
│   ├── services.py          # progression, statuts, audit, message WhatsApp
│   ├── deadlines.py         # calcul des obligations TVA/ITS/INPS/DSF
│   ├── middleware.py        # période active, cabinet, mode support
│   ├── decorators.py        # workspace_required
│   ├── views.py             # espace cabinet + portail public
│   ├── forms.py             # formulaires et validation des fichiers
│   └── management/commands/seed_demo.py
├── saas/                    # couche commerciale multi-tenant
│   ├── models.py            # Plan, Subscription, Payment, PlatformSettings
│   ├── services.py          # dates, création de tenant, paiements
│   ├── middleware.py        # blocage des abonnements inactifs
│   ├── decorators.py        # platform_admin_required
│   ├── views.py             # console super administrateur
│   └── forms.py
├── templates/
│   ├── base.html            # coquille de l'espace cabinet
│   ├── base_public.html     # connexion et portail
│   ├── saas/                # console plateforme
│   ├── clients/             # listes, fiches, formulaires
│   └── partials/            # champs, pagination, erreurs
├── static/css/style.css     # design system complet, sans CDN
├── static/js/app.js         # menu, confirmations, copie, relance, toasts
├── media/                   # fichiers déposés (non versionné)
└── db.sqlite3               # base locale (non versionnée)
```

### Choix structurants

- **Django uniquement** : templates serveur, formulaires Django, admin Django.
- **Aucun CDN** : polices système, icônes SVG inline, CSS et JS locaux.
- **Tenant = `Cabinet`** : `Subscription` est en `OneToOne` avec le cabinet.
- **Abonnement à statut calculé** : un abonnement `active` dont `ends_on` est passé
  devient `expired` sans tâche planifiée.
- **Pièces non stockées en dur** : `ItemStatus` n'existe que pour les pièces du régime
  du client ; le référentiel reste dans `checklist.py`.
- **Portail sans compte** : jeton UUID par client, révocable par régénération.
- **Journal en lecture seule** : impossible de modifier ou supprimer une entrée depuis l'admin.

---

## 6. Accorder un abonnement (scénario super admin)

1. Se connecter avec `emanuel`.
2. Aller dans **Plateforme → Entreprises → Nouvelle entreprise**.
3. Renseigner le cabinet, le propriétaire, le plan, la durée et l'essai éventuel.
4. Communiquer à l'entreprise l'identifiant et le mot de passe temporaire affichés **une seule fois**.
5. Depuis la fiche de l'entreprise :
   - **Gérer l'abonnement** : prolonger, changer de plan, suspendre, réactiver ;
   - **Paiement** : enregistrer un encaissement Mobile Money, virement ou espèces ;
   - **Ouvrir l'espace** : mode support journalisé.
6. Depuis **Plans**, ajuster les prix et les limites.

Règle appliquée : l'accès n'est autorisé que si le statut effectif est `active` ou `trial`
**et** que la date de fin n'est pas dépassée.

---

## 7. Sécurité du prototype

Mesures déjà en place :

- vérification du cabinet sur chaque client, document et période ;
- téléchargements servis par une vue protégée, jamais par une URL média directe ;
- extensions autorisées : PDF, JPG, PNG, WEBP, XLSX, XLS, CSV, DOC, DOCX ;
- limite de 10 Mo par fichier et 25 Mo par requête ;
- CSRF sur tous les formulaires, y compris le portail anonyme ;
- jetons UUID non devinables pour le portail ;
- journal d'audit horodaté avec acteur, client et détail ;
- cloisonnement des sessions et redirection des comptes non autorisés ;
- `X_FRAME_OPTIONS = DENY`, `SECURE_CONTENT_TYPE_NOSNIFF` ;
- export CSV protégé contre l'injection de formules (`=`, `+`, `-`, `@`).

À faire avant une mise en ligne :

- changer tous les mots de passe de démonstration ;
- définir `DJANGO_SECRET_KEY` et `DJANGO_DEBUG=0` ;
- renseigner `ALLOWED_HOSTS` et `CSRF_TRUSTED_ORIGINS` ;
- servir l'application derrière HTTPS (reverse proxy) ;
- migrer vers PostgreSQL si plusieurs cabinets actifs ;
- sauvegarder `db.sqlite3` **et** le dossier `media/` ;
- limiter l'accès à `/admin/` (IP, VPN ou désactivation) ;
- ajouter une limitation de tentatives de connexion ;
- vérifier les fichiers déposés (analyse antivirus) si le volume augmente.

---

## 8. Limites assumées du MVP

- SQLite et serveur de développement : pas de charge réelle.
- Calcul des échéances **indicatif** : les jours sont paramétrables, les textes
  DGI/INPS doivent être vérifiés.
- Pas d'envoi automatique WhatsApp : le message est pré-rempli, l'utilisateur envoie.
- Pas de génération de facture normalisée électronique.
- Pas de comptabilité générale ni de paie : Sèbèn collecte et suit, il ne remplace pas
  le logiciel comptable du cabinet.
- Un seul propriétaire par entreprise dans l'interface ; les autres comptes sont créés
  via l'admin Django.
- Bambara non implémenté : l'interface est en français.
- Pas de passerelle de paiement automatique : les encaissements sont saisis manuellement.

---

## 9. Feuille de route

### Avant la soutenance

- [x] Espace cabinet complet
- [x] Console super administrateur
- [x] Abonnements, plans, paiements
- [x] Portail client sans compte
- [x] Journal d'audit
- [x] Jeu de démonstration et tests
- [ ] Captures d'écran et guide de démonstration
- [ ] Scénario de test oral (5 minutes)

### Après la soutenance

- Interface bambara pour le portail client.
- Notifications SMS/WhatsApp via un fournisseur local.
- Relances programmées et tableau de suivi des réponses.
- API publique pour les logiciels comptables.
- Application mobile légère.
- Détection des incohérences (TVA vs ventes, INPS vs paie).
- Hébergement mutualisé à Bamako et sauvegardes chiffrées.

---

## 10. Avertissement

Sèbèn est un outil de **suivi et de collecte**. Les échéances affichées sont
indicatives et paramétrables. Elles ne remplacent pas les textes en vigueur ni
l'avis d'un professionnel de la comptabilité. Vérifiez toujours auprès de la DGI,
de l'INPS et de votre expert-comptable.

---

**Auteur :** DEMBELE Emanuel Tienka — Licence 3 Génie informatique, Université Bazo.
**Contexte :** projet de soutenance, Bamako, Mali.
