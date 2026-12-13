# Reprendre Sèbèn dans six mois

Ce document existe pour une seule raison : que tu puisses rouvrir le projet après une longue
pause, **sans dépendre de personne** — ni d'un agent, ni d'un souvenir.

Dernière vérification complète : 2026-12-13 (clone du dépôt GitHub → migrations → démo →
connexion → tableau de bord : tout fonctionne).

---

## 1. Les mots de passe sont écrits dans le code, pas dans une mémoire

Le mot de passe de démonstration est une constante du projet :

```
core/management/commands/seed_demo.py  →  DEMO_PASSWORD = "seben2026"
```

Il est aussi affiché dans le `README.md`. Donc **tu ne peux pas le perdre** : même si ce fichier
disparaît, `seed_demo.py` recrée les comptes avec ce mot de passe à chaque exécution.

| Compte | Mot de passe | Rôle |
|---|---|---|
| `emanuel` | `seben2026` | Super administrateur de la plateforme (`/plateforme/`) |
| `fanta` | `seben2026` | Cabinet actif, Bamako |
| `modibo` | `seben2026` | Cabinet en essai, Ségou |
| `aminata` | `seben2026` | Cabinet expiré — normal qu'elle soit bloquée |
| `awa`, `souleymane` | `seben2026` | Utilisateurs secondaires |

**Trois façons indépendantes de rentrer** (aucune ne dépend de moi) :

1. Se connecter avec `emanuel` / `seben2026`.
2. Relancer `python manage.py seed_demo` → réinitialise tous les mots de passe de démo.
3. `python manage.py changepassword emanuel` → choisir un nouveau mot de passe.
   Et si le compte n'existe plus : `python manage.py createsuperuser`.

---

## 2. Relancer l'application sur cette machine

```powershell
cd D:\Programmation\open_code_projet_par_defaut\seben

# La première fois seulement (environnement isolé)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# À chaque reprise
python manage.py migrate          # met la base à jour
python manage.py seed_demo        # facultatif : recrée la démo
python manage.py runserver 127.0.0.1:8000
```

Puis ouvrir **http://127.0.0.1:8000/** et se connecter avec `emanuel` / `seben2026`.

Versions utilisées lors de la validation : **Python 3.14.4**, **Django 6.0.6**.
Django 6 exige Python 3.12 ou plus récent.

## 3. Si le dossier local a disparu

```powershell
git clone https://github.com/ema2000623are/seben.git
cd seben
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver 127.0.0.1:8000
```

La base `db.sqlite3` n'est pas sur GitHub (volontairement) : `migrate` la recrée vide et
`seed_demo` la remplit avec les 5 cabinets, 10 PME, pièces et paiements d'exemple.

## 4. Repartir de zéro proprement

```powershell
Remove-Item db.sqlite3
python manage.py migrate
python manage.py seed_demo --reset
```

`--reset` supprime les données de démonstration puis les reconstruit, sans toucher au code.

---

## 5. Les pièges réels (ce ne sont pas les mots de passe)

| Symptôme | Cause probable | Solution |
|---|---|---|
| `python` non reconnu | Python absent du PATH ou installé ailleurs | Réinstaller Python 3.12+ en cochant « Add to PATH » |
| `ModuleNotFoundError: django` | Environnement virtuel non activé | `.\.venv\Scripts\Activate.ps1` puis `pip install -r requirements.txt` |
| `Error: That port is already in use` | Un serveur tourne déjà | `python manage.py runserver 127.0.0.1:8001` |
| Page blanche / style cassé | Fichiers statiques pas servis | Vérifier que `DEBUG=1` en local |
| « Votre abonnement a expiré » | C'est le comportement attendu pour `aminata` | Se connecter avec `fanta` ou `emanuel` |
| Base vide, aucun client | `seed_demo` pas exécuté | `python manage.py seed_demo` |
| Accès refusé partout, même avec `emanuel` | Compte supprimé ou mot de passe changé | `python manage.py changepassword emanuel` |

## 6. Ce qu'il ne faut pas faire en local

- Ne pas déployer tel quel sur Internet : `DEBUG=1` et les mots de passe de démo sont publics.
- Ne pas committer `db.sqlite3`, `media/` ni un fichier `.env` (déjà exclus par `.gitignore`).
- Ne pas changer `DEMO_PASSWORD` sans mettre à jour le `README.md`.

## 7. Où trouver quoi

| Besoin | Fichier |
|---|---|
| Installer, comprendre l'architecture, scénario de soutenance | `README.md` |
| Justification du produit et du marché | `docs/ETUDE-BESOINS-LOGICIELS-MALI.md` |
| Comptes, plans, abonnements | `saas/models.py`, `saas/services.py` |
| Clients, pièces, échéances, relances | `core/models.py`, `core/services.py`, `core/views.py` |
| Données de démonstration | `core/management/commands/seed_demo.py` |
| Réglages Django | `config/settings.py` |
