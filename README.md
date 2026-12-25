# Odoo 18 avec Docker Compose

Environnement Odoo 18 prêt à l'emploi, avec une base PostgreSQL 16, lancé via Docker Compose.

## Stack technique
- Odoo 18
- PostgreSQL 16
- Docker Compose

## Lancement
Première fois (crée la base `vtc` avec le module et des données de démonstration) :
```bash
docker compose run --rm odoo odoo -d vtc -i vtc_management --load-language=fr_FR --stop-after-init
docker compose up -d
```

Ensuite :
```bash
docker compose up -d
```

Pour remplir la base avec une année d'activité fictive (facultatif, une seule fois) :
```bash
docker compose run --rm -T odoo odoo shell -d vtc --no-http < outils/donnees_fictives.py
```

Après une modification du module :
```bash
docker compose run --rm odoo odoo -d vtc -u vtc_management --stop-after-init
docker compose restart odoo
```

## Accès local
- Odoo : http://localhost:8069 (identifiant `admin`, mot de passe `admin`, à changer hors développement)

## Module VTC : où trouver quoi
| Menu | Contenu |
|---|---|
| Tableau de bord | Situation en direct, courses à affecter, alertes, chiffres de la période |
| Courses | Suivi en direct, réservations (calendrier), toutes les courses, estimation de prix |
| Clients | Fiches (fidélité, portefeuille), réclamations, codes promo |
| Flotte | Chauffeurs, véhicules, entretien |
| Finances | Versements chauffeurs et relevés PDF, portefeuilles clients (administrateur) |
| Rapports | Analyse des courses, activité par catégorie, coûts d'entretien |
| Configuration | Catégories et tarifs, zones (administrateur) |

Lancer les tests (sur une base séparée) :
```bash
docker compose run --rm odoo odoo -d vtc_test -i vtc_management --test-tags /vtc_management --stop-after-init
```

## Base de données
- Hôte : `odoo-db`
- Utilisateur : `odoo`
- Mot de passe : `odoo`

## Modules personnalisés
Place tes modules dans `./odoo/addons`. Ce dossier est monté dans le conteneur sur `/mnt/extra-addons`.

## Arrêt
```bash
docker compose down
```
