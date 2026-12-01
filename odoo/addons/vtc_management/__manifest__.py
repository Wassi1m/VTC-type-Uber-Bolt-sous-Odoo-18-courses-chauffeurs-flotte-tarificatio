{
    'name': 'Gestion VTC (type Uber / Bolt)',
    'version': '18.0.1.1.0',
    'summary': 'Plateforme VTC : véhicules, chauffeurs, clients, courses, tarification et dispatch',
    'description': """
Gestion d'une plateforme de transport VTC / taxi
================================================
* Flotte : véhicules (assurance, visite technique), catégories de service et grilles tarifaires
* Chauffeurs : permis, CIN, disponibilité, zone, commission, statistiques
* Clients : historique et dépenses
* Courses : cycle de vie (demandée, acceptée, en cours, terminée, annulée),
  calcul automatique du prix (tarif minimum, majoration de nuit),
  affectation automatique du meilleur chauffeur disponible
* Tableau de bord, analyses (graphique / pivot) et rôles Administrateur / Opérateur
""",
    'category': 'Services',
    'author': 'Wassim MAY, Omar TORKI',
    'license': 'LGPL-3',
    'depends': ['base', 'mail'],
    'data': [
        'security/vtc_security.xml',
        'security/ir.model.access.csv',
        'data/sequence.xml',
        'data/zone_data.xml',
        'data/category_data.xml',
        'views/zone_views.xml',
        'views/category_views.xml',
        'views/vehicle_views.xml',
        'views/driver_views.xml',
        'views/client_views.xml',
        'views/ride_views.xml',
        'views/dashboard_views.xml',
        'views/menus.xml',
    ],
    'demo': ['data/demo.xml'],
    'application': True,
    'installable': True,
}
