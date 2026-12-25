from odoo import SUPERUSER_ID, api

COORDINATES = {
    'zone_tunis_centre': (36.8008, 10.1800),
    'zone_lac': (36.8380, 10.2400),
    'zone_marsa': (36.8780, 10.3240),
    'zone_carthage': (36.8540, 10.3300),
    'zone_ariana': (36.8625, 10.1956),
    'zone_menzah': (36.8400, 10.1750),
    'zone_ben_arous': (36.7530, 10.2220),
    'zone_manouba': (36.8080, 10.0970),
    'zone_aeroport': (36.8510, 10.2270),
}


def migrate(cr, version):
    """Renseigne les coordonnées des zones livrées avec le module (données « noupdate »)."""
    env = api.Environment(cr, SUPERUSER_ID, {})
    for xmlid, (latitude, longitude) in COORDINATES.items():
        zone = env.ref(f'vtc_management.{xmlid}', raise_if_not_found=False)
        if zone and not zone.latitude:
            zone.write({'latitude': latitude, 'longitude': longitude})
