from math import asin, cos, radians, sin, sqrt

from odoo import fields, models

ROAD_FACTOR = 1.35              # la route est plus longue que la ligne droite
AVERAGE_SPEED_KMH = 30.0        # vitesse moyenne en ville
SAME_ZONE_KM = 3.0              # trajet type à l'intérieur d'une même zone


class VtcZone(models.Model):
    """Zone géographique desservie (ex. : La Marsa, Lac, Ariana...).

    Les zones servent à l'affectation automatique (un chauffeur situé dans la
    zone de départ d'une course est prioritaire) et à l'estimation des distances.
    """
    _name = 'vtc.zone'
    _description = 'Zone géographique'
    _order = 'name'

    name = fields.Char('Zone', required=True)
    code = fields.Char('Code', size=6)
    latitude = fields.Float('Latitude', digits=(9, 6),
                            help="Centre de la zone. Sert à estimer la distance d'une course.")
    longitude = fields.Float('Longitude', digits=(9, 6))
    active = fields.Boolean(default=True)
    driver_ids = fields.One2many('vtc.driver', 'zone_id', 'Chauffeurs présents')
    online_driver_count = fields.Integer('Chauffeurs en ligne', compute='_compute_online_driver_count')

    _sql_constraints = [
        ('name_unique', 'unique(name)', 'Cette zone existe déjà.'),
    ]

    def _compute_online_driver_count(self):
        for zone in self:
            zone.online_driver_count = len(zone.driver_ids.filtered(lambda d: d.state == 'online'))

    def _estimate_trip(self, other):
        """Estime (distance en km, durée en min) entre deux zones.

        Retourne (0, 0) si l'une des zones n'a pas de coordonnées.
        """
        if not self or not other:
            return 0.0, 0.0
        if self == other:
            distance = SAME_ZONE_KM
        else:
            if not all((self.latitude, self.longitude, other.latitude, other.longitude)):
                return 0.0, 0.0
            lat1, lon1, lat2, lon2 = map(
                radians, (self.latitude, self.longitude, other.latitude, other.longitude))
            h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
            distance = 2 * 6371 * asin(sqrt(h)) * ROAD_FACTOR
        return round(distance, 1), round(distance / AVERAGE_SPEED_KMH * 60)
