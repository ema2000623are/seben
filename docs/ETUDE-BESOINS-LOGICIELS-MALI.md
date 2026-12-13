# Le Mali a-t-il besoin de nouveaux logiciels ?

## Cartographie des besoins des entreprises maliennes — décembre 2026

**Auteur :** Emanuel Tienka Dembélé, avec OpenCode
**Objet :** identifier les besoins logiciels des entreprises maliennes, distinguer ce qui est déjà servi de ce qui reste ouvert, puis choisir un MVP à construire.

---

> **Méthode et limites**
>
> Cette étude est une **recherche documentaire**, pas une enquête terrain. Elle croise :
> - les données officielles de l'INSTAT (Recensement général des unités économiques, RGUE 2021, publié en 2024-2025) ;
> - les textes et portails de la DGI (facture normalisée, e-Impôt) et de l'INPS (télédéclaration) ;
> - les données de l'APSFD/BCEAO sur la microfinance ;
> - les sites et tarifs publics des éditeurs présents au Mali.
>
> Les chiffres d'éditeurs sont signalés comme tels. Les scores de la matrice sont des **jugements argumentés**, pas des mesures. La prochaine étape indispensable est une enquête de terrain : un kit de 20 questions est proposé en annexe.

---

## 1. En bref

| Constat | Chiffre | Conséquence pour un éditeur |
|---|---|---|
| Unités économiques recensées | **290 011** | Le marché existe, mais il est émietté. |
| Part du secteur informel | **98 %** | Le client type n'a ni comptable, ni serveur, ni carte bancaire. |
| Activité dominante | **67 % commerce** | La caisse et le stock sont la porte d'entrée. |
| Très petites et petites entreprises (TPPE) | **212 438** | Cœur du marché adressable. |
| Dont nano-entreprises (< 5 M FCFA de CA/an) | **167 858 (81 %)** | Capacité à payer très faible : il faut un prix hebdomadaire, pas un abonnement annuel. |
| Entreprises formelles | **5 505 (2 %)** | Le B2B « classique » est un marché de niche. |
| Dirigeants propriétaires | **90 %** | Le décideur est celui qui tient la caisse. |
| Dirigeants sans instruction ou école coranique | **42 %** | L'écrit et le français ne suffisent pas : icônes, audio, bambara. |
| Entreprises de moins de 30 M FCFA de CA et moins de 10 salariés | **96 %** | Les prix des logiciels occidentaux sont hors sol. |
| Unités à Bamako | **39 %** | Commencer à Bamako, puis Koulikoro (21 %) et Sikasso (15 %). |

**Conclusion en une phrase :** le Mali n'a pas un problème d'idées de logiciels. Il a un problème de **prix, de simplicité, de fonctionnement hors ligne et de distribution**. Le gagnant ne sera pas celui qui code le plus de fonctionnalités, mais celui qui tient dans la poche d'un commerçant, fonctionne sans réseau et parle sa langue.

---

## 2. Radiographie du tissu économique

### 2.1 Une économie de très petites unités

Le RGUE 2021 de l'INSTAT a dénombré **290 011 unités économiques**, dont **278 010** exploitables hors institutions sans but lucratif. La répartition est écrasante :

| Secteur | Unités | Part |
|---|---:|---:|
| Commerce | 188 069 | 67,6 % |
| Industrie | 51 284 | 18,4 % |
| Services | 38 069 | 13,7 % |
| Construction | 481 | 0,2 % |

Parmi les TPPE, **81,4 % sont des nano-entreprises** (moins de 5 millions FCFA de chiffre d'affaires annuel), contre 18,6 % de micro-entreprises. Autrement dit : la majorité des « entreprises » maliennes ressemblent davantage à une boutique, un atelier ou un étal qu'à une PME au sens administratif.

### 2.2 Le formel est une exception

- **98 %** des unités économiques sont informelles.
- **5 505** seulement sont formelles, soit **2 %**.
- **13 %** des unités déclarent détenir au moins un numéro administratif.
- **46 %** des unités formelles élaborent une déclaration statistique et fiscale (DSF).

Cela ne veut pas dire que le formel ne paie pas : cela veut dire que **le marché solvable est concentré** sur quelques milliers d'entreprises, leurs comptables, leurs banques et leurs bailleurs. Le reste est un marché de volume, à très faible panier moyen.

### 2.3 Le dirigeant type

- **90 %** des TPPE sont dirigées par leur propriétaire.
- **19 %** des dirigeants n'ont jamais été scolarisés, **23 %** ont fréquenté l'école coranique, **24 %** le primaire.
- Le smartphone est l'outil numérique le plus répandu ; très peu d'unités ont un site web, un informaticien ou un logiciel de gestion.
- Les obstacles cités sont le **coût** (58,3 % des PME africaines selon une synthèse Deloitte reprise par la presse malienne), les **compétences** (32 %) et l'**infrastructure**.

### 2.4 Le numérique existant

Le Mali n'est pas un désert numérique :

- **Mobile money** : Orange Money et Moov Money dominent ; des agrégateurs (Kori, Babimo, PayDunya, Moneroo, CinetPay) permettent d'encaisser avec une seule API. Frais marchands de l'ordre de **1 à 1,5 %**, règlement à **T+1/T+2**, timeouts USSD de **60 à 120 secondes**. (Chiffres d'éditeurs, à vérifier contractuellement.)
- **Paiement en ligne** : l'API Orange Money est réservée aux marchands enregistrés, avec KYC et validation opérateur. Comptez **7 à 15 jours** d'intégration, dont 3 à 7 jours d'ouverture de compte marchand.
- **Fiscalité** : portail **e-Impôt** de la DGI depuis 2019, paiement électronique depuis décembre 2021, extension progressive aux grandes et moyennes entreprises.
- **Social** : télédéclaration INPS depuis 2014 ; déclaration mensuelle pour les employeurs de plus de 9 salariés, trimestrielle en dessous ; ITS déclaré et versé au plus tard le 15 du mois suivant.
- **Facturation** : le décret **n° 2022-0733/PT-RM du 25 novembre 2022** impose une **facture normalisée papier** sécurisée par hologramme ou sticker, avec QR code, NIF, RCCM, NINA et TVA à **18 %**. La facture électronique structurée n'est **pas obligatoire** fin 2026 ; la DGI la liste comme réforme future.

### 2.5 Le vrai goulot d'étranglement

Ce n'est ni la fibre ni le smartphone : c'est la **continuité de service**. Coupures d'électricité, réseau qui tombe, téléphone partagé, données prépayées chères. Un logiciel qui exige Internet pour afficher le solde d'un client à crédit est inutilisable au comptoir. **Le hors-ligne n'est pas un confort, c'est la condition d'existence.**

---

## 3. Les dix besoins logiciels, par ordre de fréquence

| # | Besoin | Qui souffre | Ce qui se fait aujourd'hui | Opportunité |
|---|---|---|---|---|
| 1 | **Encaisser et suivre la caisse** | Boutiques, maquis, pharmacies, gares | Cahier, calculatrice, Excel | Élevée mais concurrence forte |
| 2 | **Savoir qui doit quoi** (crédit client) | Toutes les boutiques de quartier | Cahier « ardoise », mémoire | **Très élevée**, peu ou mal couvert |
| 3 | **Suivre le stock et les ruptures** | Alimentation, quincaillerie, pharmacie | Inventaire mensuel, estimation | Élevée |
| 4 | **Facturer conforme** (facture normalisée) | PME formelles, prestataires | Imprimeur, talon papier, Word | Moyenne, croissante avec les contrôles |
| 5 | **Payer et être payé** (mobile money) | E-commerce, écoles, cliniques | Numéro marchand, virement manuel | Moyenne, dépend des opérateurs |
| 6 | **Paie et obligations sociales** | PME de 5 à 200 salariés | Excel, cabinet, logiciel local | Moyenne, déjà bien servie |
| 7 | **Comptabilité et DSF** | PME formelles, cabinets | Sage, Excel, cabinet | Moyenne, servie mais peu collaborative |
| 8 | **Vendre et communiquer** (WhatsApp) | Tous | WhatsApp Business, statuts | Faible en tant que logiciel ; forte en tant que canal |
| 9 | **Piloter plusieurs sites** | Distributeurs, boutiques multi-points | Téléphone, visites | Moyenne, plutôt pour les 5 505 formelles |
| 10 | **Protéger les données et les personnes** | PME, écoles, cliniques | Antivirus gratuit, sauvegardes USB | **Élevée mais difficile à monétiser** |

---

## 4. Cartographie sectorielle

### 4.1 Commerce de détail et alimentation

| | |
|---|---|
| **Client type** | Boutique de quartier, alimentation générale, quincaillerie, prêt-à-porter |
| **Douleur n°1** | Le crédit accordé aux clients : 20 à 30 % des créances ne reviennent jamais (ordre de grandeur d'éditeurs, à vérifier) |
| **Douleur n°2** | La rupture de stock sur les produits qui tournent |
| **Solution actuelle** | Cahier, mémoire, WhatsApp, parfois Excel |
| **Capacité à payer** | 2 000 à 10 000 FCFA/mois selon la taille |
| **Concurrence** | Madata, nexAfrik (Bara Group), SC-TECH, Jookko (Sénégal), StockPlus, Jabali, digabloPos |
| **Verdict** | **Gros volume, faible panier, support intensif.** Le vrai différenciateur : hors-ligne, bambara audio, prix hebdomadaire, relance WhatsApp en un clic. |

### 4.2 Gros et demi-gros

| | |
|---|---|
| **Client type** | Distributeur, importateur, dépôt de boissons ou de ciment |
| **Douleur** | Stock multi-dépôts, créances clients, tournées de livraison, prix par client |
| **Solution actuelle** | Excel, cahier, logiciel comptable |
| **Capacité à payer** | 25 000 à 150 000 FCFA/mois |
| **Concurrence** | Madata, SmartERP, Sage, solutions sur mesure |
| **Verdict** | **Marché solvable mais exigeant** : il faut de la compta, du multi-site et du support. |

### 4.3 Pharmacies

| | |
|---|---|
| **Client type** | Officine privée (environ 600 au Mali selon un annuaire d'éditeur) |
| **Douleur** | Péremptions, lots, ruptures, caisse, tiers payant AMO |
| **Solution actuelle** | Logiciel de gestion (45 % des officines l'utilisent pour les péremptions selon une étude de 2020), cahier |
| **Capacité à payer** | 950 000 à 1 500 000 FCFA en licence définitive + mise en service (tarif Sanki Pharma One) |
| **Concurrence** | Sanki Pharma One (2 669 produits de la nomenclature, 609 officines dans l'annuaire), SANTAREX, solutions locales |
| **Verdict** | **Déjà servi, mais cher.** Une offre à 15 000-25 000 FCFA/mois, hors-ligne, avec AMO, pourrait prendre le bas du marché. |

### 4.4 Restauration et maquis

| | |
|---|---|
| **Client type** | Restaurant, maquis, fast-food de quartier |
| **Douleur** | Commandes, addition, stock, vols, additions oubliées |
| **Solution actuelle** | Carnet, mémoire, caisse enregistreuse basique |
| **Capacité à payer** | 5 000 à 20 000 FCFA/mois |
| **Concurrence** | Faible offre locale spécialisée |
| **Verdict** | **Volume, faible panier, forte rotation.** Bon terrain d'essai pour une caisse tactile, mauvais produit seul. |

### 4.5 Écoles privées

| | |
|---|---|
| **Client type** | École fondamentale, lycée privé, groupe scolaire, franco-arabe |
| **Douleur** | Recouvrement des frais, bulletins, absences, communication aux parents |
| **Solution actuelle** | Cahier de reçus, Excel, WhatsApp |
| **Capacité à payer** | 10 000 à 50 000 FCFA/mois ; 150 000 FCFA/an pour une école de 300 élèves (Scolynx) |
| **Concurrence** | **Très forte** : Walan, Major, School Manager, Scolynx, GES-SCO, EduX, MITICSchool, SAME IA, AfricScol, GestScolaire |
| **Verdict** | **Saturé.** Ne pas y aller seul, sauf avec un angle très spécifique (franco-arabe, groupes scolaires, paiement Mobile Money natif). |

### 4.6 Santé (cabinets, cliniques, laboratoires)

| | |
|---|---|
| **Client type** | Cabinet médical, clinique, polyclinique, laboratoire |
| **Douleur** | Dossier patient, rendez-vous, ordonnances, caisse, tiers payant |
| **Solution actuelle** | Papier, Excel, Cinz@n (72 établissements), logiciels locaux |
| **Capacité à payer** | 12 000 à 35 000 FCFA/mois (SANTAREX), sur mesure au-delà |
| **Concurrence** | **Forte** : Cinz@n, MedSynchrone, 4clinics, SANTAREX, Kènèya+, Niowi, ClinicPro, Kènèya Koura |
| **Verdict** | **Saturé sur le haut, ouvert sur le bas** : cabinets isolés, sages-femmes, kinés, dentistes. |

### 4.7 Transport interurbain et gares

| | |
|---|---|
| **Client type** | Compagnie de transport, coopérative, gare routière |
| **Douleur** | Vente de billets, fraude, commissions des agents, bagages, manifeste, clôture de caisse |
| **Solution actuelle** | Carnet à souches, vendeurs dans la gare, WhatsApp |
| **Capacité à payer** | 50 000 à 150 000 FCFA/mois par gare, ou 25 à 50 FCFA par billet |
| **Concurrence** | **Forte sur le B2C** (Billet223, DIRAA, BilletPlus, SapsapTicket, BilletRapide, Heva Billets, NAFA), **faible sur le back-office de gare** |
| **Verdict** | **Angle mort intéressant** : les plateformes vendent au voyageur, personne n'outille le guichet, le chef de gare et la coopérative. Opérationnellement lourd. |

### 4.8 Coopératives agricoles

| | |
|---|---|
| **Client type** | Société coopérative de producteurs de coton (7 610 SCPC, 200 000 producteurs), céréales, maraîchage |
| **Douleur** | Liste des membres, pesée, intrants à crédit, traçabilité, transparence, assemblées |
| **Solution actuelle** | Cahier, listes papier, Excel, appui des projets |
| **Capacité à payer** | Faible seule, forte via un projet ou une faîtière (budget bailleur) |
| **Concurrence** | Faible en SaaS local ; plateformes régionales et projets |
| **Verdict** | **Gros besoin, cycle de vente long**, dépend des bailleurs. À garder pour plus tard ou via un partenariat. |

### 4.9 ONG et projets de développement

| | |
|---|---|
| **Client type** | ONG nationales et internationales, projets financés |
| **Douleur** | Suivi des bénéficiaires, indicateurs bailleurs, collecte terrain, rapports |
| **Solution actuelle** | Excel, Kobo/ODK, enquêteurs, consultants |
| **Capacité à payer** | 100 000 à 500 000 FCFA/mois, mais achats longs |
| **Concurrence** | Kobo, OpenDataKit, CommCare, solutions sur mesure |
| **Verdict** | **Solvable mais lent** : bons revenus, mauvaise trésorerie pour un solo. |

### 4.10 BTP et artisans

| | |
|---|---|
| **Client type** | Maçon, menuisier, électricien, petite entreprise de construction |
| **Douleur** | Devis, métré, suivi de chantier, matériaux, paiements par tranches |
| **Solution actuelle** | Cahier, téléphone, photos WhatsApp |
| **Capacité à payer** | 5 000 à 25 000 FCFA/mois |
| **Concurrence** | Faible |
| **Verdict** | **Besoin réel, mais client dispersé et peu équipé.** Nécessite une distribution par les quincailleries ou les syndicats. |

### 4.11 Cabinets comptables et services professionnels

| | |
|---|---|
| **Client type** | Cabinet comptable, expert-comptable, consultant fiscal |
| **Douleur** | Collecter les pièces des clients, respecter les échéances, produire la DSF, relancer |
| **Solution actuelle** | WhatsApp, email, classeurs, Sage/Cegid, Excel |
| **Capacité à payer** | 50 000 à 250 000 FCFA/mois par cabinet |
| **Concurrence** | Sage, SangoCompta, Madata, outils de facturation ; **peu de plateformes de collaboration cabinet-client** |
| **Verdict** | **Le meilleur rapport revenu/effort** : un cabinet = 20 à 200 PME. |

### 4.12 Cybercafés et centres de formation

| | |
|---|---|
| **Client type** | Cybercafé, centre de formation, école informatique |
| **Douleur** | Gestion des postes, temps, impressions, inscriptions |
| **Solution actuelle** | Cahier, minuteur, logiciel de cybercafé ancien |
| **Capacité à payer** | Faible |
| **Concurrence** | Faible mais marché en déclin (smartphone + data) |
| **Verdict** | **À éviter comme cœur de produit**, sauf comme service annexe. |

---

## 5. Qui vend déjà quoi

| Catégorie | Acteurs visibles | Prix indicatifs | Ce qu'ils laissent ouvert |
|---|---|---|---|
| ERP / caisse PME | Madata, nexAfrik, SC-TECH, SmartERP, Jookko, StockPlus, Jabali | 15 000 FCFA/mois et plus ; licence parfois | Le nano-commerce, l'analphabétisme, le hors-ligne total, le bambara |
| Paie / RH | Mali System (RHPaie), DS-RH Visualis, newERP Coris, EBC Paie, PayFlow, AfricaPaieRH, module Odoo | 15 000 à 499 000 FCFA/mois | Le bas du marché, l'intégration cabinet |
| Scolaire | Walan, Major, School Manager, Scolynx, GES-SCO, EduX, MITICSchool, SAME IA, AfricScol | 10 000 à 50 000 FCFA/mois ; 150 000 FCFA/an | Presque rien : c'est saturé |
| Pharmacie | Sanki Pharma One, SANTAREX, locaux | 950 000 à 1 500 000 FCFA en licence | Le petit officine à petit budget |
| Santé | Cinz@n, MedSynchrone, 4clinics, SANTAREX, Kènèya+, Niowi, ClinicPro | 12 000 à 35 000 FCFA/mois | Les praticiens isolés |
| Transport | Billet223, DIRAA, BilletPlus, SapsapTicket, BilletRapide, Heva, NAFA | Commission ou frais de service | Le back-office des gares et coopératives |
| Paiement | Kori, Babimo, PayDunya, Moneroo, CinetPay, Niobi | 1 à 1,5 % + intégration | La réconciliation automatique côté PME |
| Comptabilité | Sage, SangoCompta, Madata, cabinets | Variable | La collaboration cabinet-client, la collecte des pièces |

**Lecture :** le marché « visible » est plus concurrentiel qu'on ne le croit. Les dix acteurs scolaires, les six acteurs de paie et les sept plateformes de billetterie le prouvent. La bonne question n'est donc pas « quel logiciel manque ? » mais **« quel client est mal servi par les logiciels existants ? »**.

---

## 6. Les six angles morts

### 6.1 Le nano-commerce et le crédit de quartier

Le cœur du marché (167 858 nano-entreprises) est trop petit pour les ERP à 15 000 FCFA/mois et trop informel pour les banques. Le besoin n°1 n'est pas la comptabilité : c'est **« qui me doit combien, et depuis quand ? »**. Une ardoise numérique à 2 000-3 000 FCFA/mois, qui marche sans réseau, avec relance WhatsApp et voix en bambara, n'a pas de concurrent direct crédible.

**Risque :** panier faible, support élevé, recouvrement des abonnements difficile.

### 6.2 La conformité fiscale et sociale des PME

Facture normalisée, TVA à 18 %, ITS, INPS, AMO, DSF, e-Impôt : le formalisme augmente plus vite que les compétences. Les PME dépendent de leur comptable, qui travaille sur WhatsApp et Excel. **Une plateforme qui organise la collecte des pièces, les échéances et les preuves** a un payeur clair : le cabinet.

### 6.3 L'interopérabilité

Chaque école, chaque pharmacie, chaque clinique a son logiciel. Les données ne sortent pas. Les cabinets ressaisissent. Les banques ne voient rien. Une **couche d'export/import normalisée** (CSV, PDF, API) serait utile, mais se vend mal seule.

### 6.4 La confiance numérique des PME

Sauvegardes, mots de passe, phishing Mobile Money, faux ordres de virement, usurpation de numéro : les PME sont des cibles faciles. C'est le terrain de MaliPhish. Mais **la sécurité se vend difficilement seule** ; elle se vend mieux attachée à un produit qui contient des données (caisse, comptabilité, santé).

### 6.5 Le back-office du transport

Les plateformes B2C vendent des billets, mais la gare continue de tenir ses comptes sur un cahier : commissions des vendeurs, bagages, départs, manifeste, caisse. **Personne n'outille le chef de gare.** Attention : métier très opérationnel, avec des acteurs informels et parfois conflictuels.

### 6.6 La maintenance et la reprise de données

Beaucoup de PME ont acheté un logiciel il y a cinq ans, ont perdu le prestataire, et n'osent plus toucher à la base. **La reprise, la migration et la maintenance** sont un besoin réel, peu glamour, mais immédiatement monétisable.

---

## 7. Matrice de priorisation

Notes de 1 à 5. Pour la concurrence, **5 = peu de concurrence** (c'est mieux).

| Opportunité | Douleur | Capacité à payer | Taille | Concurrence | Faisabilité solo | Récurrence | Défendabilité | **Total /40** |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Back-office des gares / transport | 5 | 4 | 4 | 5 | 3 | 5 | 5 | **31** |
| Collaboration cabinet comptable ↔ PME | 4 | 5 | 3 | 4 | 4 | 5 | 4 | **29** |
| Coopératives agricoles | 5 | 4 | 4 | 5 | 2 | 4 | 4 | **28** |
| Cybersécurité / confiance PME | 3 | 3 | 4 | 5 | 4 | 4 | 4 | **27** |
| Caisse + crédit nano-commerce | 5 | 2 | 5 | 2 | 5 | 4 | 3 | **26** |
| ONG / suivi-évaluation | 4 | 5 | 3 | 4 | 3 | 4 | 3 | **26** |
| Cliniques et cabinets isolés | 4 | 4 | 3 | 3 | 3 | 4 | 3 | **24** |
| Pharmacies à petit budget | 4 | 5 | 3 | 2 | 3 | 4 | 3 | **24** |
| Artisans / BTP | 4 | 3 | 4 | 4 | 3 | 3 | 2 | **23** |
| Écoles privées | 4 | 3 | 4 | 1 | 4 | 4 | 2 | **22** |
| Restauration / maquis | 3 | 2 | 4 | 3 | 5 | 3 | 2 | **22** |

**Ce que dit la matrice :** les gares arrivent en tête, mais avec la plus faible faisabilité solo. Les cabinets comptables offrent le meilleur compromis revenu/effort. Le nano-commerce a la plus grande taille mais la plus faible capacité à payer.

---

## 8. Trois projets à construire

### Projet A — « Sèbèn » : le plateau de conformité cabinet ↔ PME

**Promesse :** le cabinet voit, en un écran, quelles pièces manquent à chaque client, quelles échéances arrivent, et ce qui est prêt pour la DSF.

**Client payeur :** le cabinet comptable (20 à 200 clients), pas la PME.

**MVP (6 à 8 semaines) :**
1. Multi-tenant simple : un espace par cabinet, un espace par client.
2. Liste des clients avec régime (réel / synthétique), NIF, échéances.
3. Checklist de pièces par mois : ventes, achats, banque, mobile money, paie, impôts.
4. Demande de pièces + upload photo/PDF + relance WhatsApp pré-remplie.
5. Calendrier des obligations : TVA le 15, ITS le 15, INPS (mensuel ou trimestriel), DSF annuelle.
6. Validation : « reçu », « vérifié », « manquant », avec journal d'audit.
7. Export ZIP par client et par période ; export CSV pour Sage/Excel.
8. Rôles : associé, collaborateur, client ; journal des accès.

**Prix :** 25 000 FCFA/mois pour 20 clients, 50 000 FCFA/mois pour 50 clients, ou 1 000 FCFA/client/mois. Essai gratuit 3 mois pour les 5 premiers cabinets.

**Go-to-market :** 10 cabinets de Bamako, démarchage direct, démonstration sur leurs vrais dossiers, partenariat avec l'ordre des experts-comptables.

**Risques :** conservatisme des cabinets, double saisie avec Sage, confidentialité. **Parade :** import/export, pas de remplacement de la compta, chiffrement et journal d'audit.

**Pourquoi c'est défendable :** le cabinet ne change pas d'outil de collecte quand il tient 100 clients dedans. Et chaque cabinet ouvre 20 à 200 PME.

---

### Projet B — « Jatigi » : la caisse et le carnet de crédit du quartier

**Promesse :** le commerçant voit le solde de crédit d'un client en deux secondes, même sans réseau, et relance par WhatsApp en un clic.

**Client payeur :** la boutique (micro-entreprise), plus tard l'IMF ou le grossiste.

**MVP (6 à 8 semaines) :**
1. PWA hors-ligne : produits, ventes, encaissements, stock.
2. Compte client : plafond, échéance, versements partiels, solde.
3. Relance WhatsApp avec le détail de la dette.
4. Reçu 80 mm imprimable ou envoyé en photo.
5. Tableau de bord : CA du jour, encours total, top débiteurs, alertes stock.
6. Mode débutant : icônes, gros boutons, audio bambara, saisie au clavier ou au doigt.
7. Sauvegarde/export CSV ; restauration.
8. Multi-boutique plus tard.

**Prix :** 3 000 FCFA/mois ou 750 FCFA/semaine par Orange Money ; gratuit jusqu'à 30 clients, puis payant. Alternative : 100 FCFA par relance SMS, ou sponsoring par un grossiste.

**Go-to-market :** porte-à-porte dans un quartier pilote (Bamako, commune IV ou VI), 20 boutiques, formation de 30 minutes, groupe WhatsApp d'entraide.

**Risques :** faible panier, support intensif, concurrence nombreuse. **Parade :** simplicité radicale, prix hebdomadaire, bouche-à-oreille, données de crédit comme actif.

**Vision :** le carnet de crédit devient un historique de remboursement. Demain, les IMF (116 SFD, 1,58 million de clients, 191 milliards FCFA de crédits) peuvent l'utiliser pour scorer des emprunteurs aujourd'hui invisibles. C'est là que se trouve la vraie valeur.

---

### Projet C — « Sira » : le back-office des gares et coopératives de transport

**Promesse :** chaque billet vendu, chaque bagage, chaque commission d'agent et chaque clôture de caisse sont tracés, sans refuser le papier.

**Client payeur :** la gare, la compagnie ou la coopérative.

**MVP (8 à 10 semaines) :**
1. Départs et véhicules : lignes, horaires, capacité, prix.
2. Vente au guichet : siège, passager, bagages, mode de paiement.
3. Billet QR imprimable ou envoyé par SMS/WhatsApp.
4. Comptes agents : ventes, commissions, remises de caisse, écarts.
5. Manifeste de départ et contrôle à l'embarquement.
6. Clôture de caisse par agent et par jour.
7. Tableau de bord gare : recettes, taux de remplissage, impayés.

**Prix :** 75 000 FCFA/mois par gare, ou 25 FCFA par billet, avec un minimum.

**Go-to-market :** une gare pilote à Bamako (Sogoniko, Faladié), un partenariat avec une compagnie, présence physique les premiers mois.

**Risques :** gouvernance informelle, cash, sécurité, syndicats. **Parade :** commencer par une gare privée ou une coopérative, pas par la gare publique.

---

## 9. Recommandation

### 9.1 Le choix rationnel : Projet A

Pour un développeur solo, le **Projet A** est le meilleur point de départ :

- **Payeur identifiable** : un cabinet qui facture déjà ses clients.
- **Panier élevé** : 25 000 à 50 000 FCFA/mois, pas 3 000.
- **Pas de logistique** : pas de terminal, pas de formation de masse, pas de cash.
- **Distribution démultipliée** : 20 cabinets = 400 à 4 000 PME touchées.
- **Récurrence forte** : la conformité revient chaque mois.
- **Terrain de la cybersécurité** : coffre-fort de documents, journal d'audit, gestion des accès — ton avantage.

### 9.2 Le choix « impact » : Projet B

Si l'objectif est de toucher le plus grand nombre et de construire un actif de données, choisis **B**. Mais prépare-toi à un produit plus simple, moins cher, avec plus de support et une monétisation plus lente.

### 9.3 Le choix « blue ocean » : Projet C

Si tu as un contact dans une gare ou une coopérative de transport, **C** est le moins concurrentiel. Mais c'est un métier de terrain, pas un métier de code.

### 9.4 Plan 90 jours (pour A)

| Semaine | Objectif | Livrable |
|---|---|---|
| 1-2 | 10 entretiens de cabinets + 5 PME | Grille de pièces et échéances validée |
| 3-4 | Maquette cliquable | Parcours « demander une pièce » et « voir les manquants » |
| 5-8 | MVP | Multi-tenant, upload, checklist, relances, export |
| 9-10 | Pilote | 2 cabinets, 20 clients, 1 mois réel |
| 11-12 | Boucle | Corrections, tarifs, premier contrat payant |
| 13 | Décision | Continuer, pivoter ou arrêter |

**Critère de succès du pilote :** au moins 70 % des pièces demandées sont déposées dans l'outil (et non par WhatsApp), et le cabinet gagne au moins 3 heures par mois et par client.

---

## 10. Kit d'enquête terrain

### Pour un commerçant (15 minutes)

1. Combien de clients vous doivent de l'argent aujourd'hui ?
2. Quel est le montant total approximatif ?
3. Comment notez-vous une dette ? Où est le cahier ?
4. Que se passe-t-il si le cahier est perdu ?
5. Combien de fois par mois un client conteste-t-il une dette ?
6. Comment relancez-vous ? Téléphone, WhatsApp, visite ?
7. Avez-vous déjà perdu de l'argent à cause d'une dette oubliée ? Combien ?
8. Quel produit vous manque le plus souvent ?
9. Comment savez-vous qu'il faut recommander ?
10. Utilisez-vous Orange Money ou Moov Money au comptoir ?
11. Combien payez-vous par mois pour un service qui vous ferait gagner du temps ?
12. Avez-vous un smartphone ? Quel modèle ? Avez-vous de l'Internet dessus ?
13. Savez-vous lire le français ? Le bambara ?
14. Accepteriez-vous une voix en bambara pour saisir une vente ?
15. Que faudrait-il pour que vous abandonniez le cahier ?

### Pour un cabinet comptable (20 minutes)

1. Combien de clients suivez-vous ? Quels régimes ?
2. Comment collectez-vous les pièces aujourd'hui ?
3. Combien de relances par client et par mois ?
4. Quelles pièces manquent le plus souvent ?
5. Combien de temps passez-vous à relancer ?
6. Comment produisez-vous la DSF ? Avec quel outil ?
7. Quelles échéances sont les plus difficiles à tenir ?
8. Utilisez-vous Sage, Cegid, Excel, autre ?
9. Accepteriez-vous un portail client, ou est-ce que WhatsApp suffit ?
10. Combien seriez-vous prêt à payer par mois pour 50 clients ?
11. Quelles données ne voudriez-vous jamais mettre dans le cloud ?
12. Qui décide de l'achat dans le cabinet ?

---

## 11. Sources principales

- INSTAT Mali, **RGUE 2021**, rapport de dénombrement et rapport thématique TPPE :
  <https://instat-mali.org/fr/publications/recensement-general-des-unites-economiques>
- INSTAT Mali, **Rapport thématique TPPE** :
  <https://www.instat-mali.org/laravel-filemanager/files/shares/rgue/rapport-thematique-tppe_rgue.pdf>
- DGI Mali, **décret n° 2022-0733/PT-RM du 25 novembre 2022** sur la facture normalisée :
  <https://www.dgi.gouv.ml/institution-du-systeme-securise-de-factures-normalisee-le-president-de-la-transition-signe-le-decret>
- DGI Mali, **e-Impôt** :
  <https://dgi.gouv.ml/e-impot-services-en-ligne/>
- INPS Mali, **télédéclaration** :
  <https://teledeclaration.inps.ml:8084/inps>
- APSFD / BCEAO, données microfinance 2024 (reprises par Monde des Banques) :
  <https://mondedesbanques.com/mali/microcredit-mali/microcredits-au-mali-en-2026>
- Orange Developer, **Orange Money Web Payment** :
  <https://developer.orange.com/apis/om-webpay>
- Kori, **API marchand Mali** :
  <https://docs.kori.ml/fr/introduction>
- Tarifs et positionnements : Madata, nexAfrik, Jookko, Sanki Pharma One, Walan, Scolynx, newERP Coris, EBC Paie, PayFlow, SANTAREX.
- Presse et analyses : Mali Actu, Emploi et Moi, Revue ISG (Traore et al., 2025), Banque mondiale (transports urbains), OIT (coopératives coton).

---

## 12. Ce qu'il faut retenir

1. **Le marché est immense en nombre, minuscule en panier moyen.** Il faut choisir : volume à bas prix ou niche à panier élevé.
2. **Le hors-ligne est non négociable.** Toute démonstration qui exige Internet échoue au comptoir.
3. **Le français et l'écrit excluent une partie du marché.** Icônes, audio, bambara.
4. **Les verticales visibles sont déjà prises.** La scolaire, la pharmacie, la paie et la santé ont 5 à 10 acteurs chacune.
5. **Les meilleurs angles morts sont ennuyeux** : conformité, collecte de pièces, back-office de gare, reprise de données.
6. **Le cabinet comptable est le meilleur canal B2B2B** : il tient déjà la confiance et les données de dizaines de PME.
7. **La cybersécurité se vend attachée à un produit**, pas seule.
8. **La distribution est le vrai produit.** Sans réseau de vente, même le meilleur code meurt.
