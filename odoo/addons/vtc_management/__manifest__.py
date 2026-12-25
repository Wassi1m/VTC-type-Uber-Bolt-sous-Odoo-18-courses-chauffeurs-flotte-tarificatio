{
    'name': 'Gestion VTC (type Uber / Bolt)',
    'version': '18.0.2.0.0',
    'summary': 'Plateforme VTC : véhicules, chauffeurs, clients, courses, tarification et dispatch',
    'description': """
Gestion d'une plateforme de transport VTC / taxi
================================================
* Flotte : véhicules (assurance, visite technique), catégories de service et grilles tarifaires
* Chauffeurs : permis, CIN, disponibilité, zone, commission, statistiques
* Clients : historique et dépenses
* Courses : cycle de vie (demandée, acceptée, en cours, terminée, annulée),
  calcul automatique du prix (tarif minimum, majoration de nuit),
  affectation automatique du meilleur chauffeur disponible, reçu PDF
* Réservations à l'avance : calendrier et affectation automatique 30 min avant le départ
* Estimation de prix par catégorie, distance estimée d'après les zones
* Fidélité (Bronze / Argent / Or), portefeuille client, codes promo, réclamations
* Entretien des véhicules et alertes avant expiration des documents
* Versements chauffeurs (espèces / carte / portefeuille) avec relevé PDF
* Tableau de bord en direct, analyses (graphique / pivot) et rôles Administrateur / Opérateur
""",
    'category': 'Services',
    'author': 'Wassim MAY, Omar TORKI',
    'license': 'LGPL-3',
    'depends': ['base', 'mail', 'web'],
    'data': [
        'security/vtc_security.xml',
        'security/ir.model.access.csv',
        'data/sequence.xml',
        'data/zone_data.xml',
        'data/category_data.xml',
        'data/cron.xml',
        'report/ride_receipt.xml',
        'report/payout_statement.xml',
        'views/wizard_views.xml',
        'views/zone_views.xml',
        'views/category_views.xml',
        'views/vehicle_views.xml',
        'views/driver_views.xml',
        'views/client_views.xml',
        'views/ride_views.xml',
        'views/promo_views.xml',
        'views/complaint_views.xml',
        'views/maintenance_views.xml',
        'views/payout_views.xml',
        'views/dashboard_views.xml',
        'views/menus.xml',
    ],
    'demo': ['data/demo.xml', 'data/demo_extra.xml'],
    'assets': {
        'web.assets_backend': ['vtc_management/static/src/dashboard/*'],
    },
    'application': True,
    'installable': True,
}
