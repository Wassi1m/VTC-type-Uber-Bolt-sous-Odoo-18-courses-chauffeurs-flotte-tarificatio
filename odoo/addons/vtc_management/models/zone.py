from odoo import fields, models


class VtcZone(models.Model):
    """Zone géographique desservie (ex. : La Marsa, Lac, Ariana...).

    Les zones servent à l'affectation automatique : un chauffeur situé dans la
    zone de départ d'une course est prioritaire.
    """
    _name = 'vtc.zone'
    _description = 'Zone géographique'
    _order = 'name'

    name = fields.Char('Zone', required=True)
    code = fields.Char('Code', size=6)
    active = fields.Boolean(default=True)
    driver_ids = fields.One2many('vtc.driver', 'zone_id', 'Chauffeurs présents')
    online_driver_count = fields.Integer('Chauffeurs en ligne', compute='_compute_online_driver_count')

    _sql_constraints = [
        ('name_unique', 'unique(name)', 'Cette zone existe déjà.'),
    ]

    def _compute_online_driver_count(self):
        for zone in self:
            zone.online_driver_count = len(zone.driver_ids.filtered(lambda d: d.state == 'online'))
