import pytz

from odoo import Command, _, api, fields, models
from odoo.exceptions import UserError

from ..models.common import TUNIS_TZ
from ..models.ride import NIGHT_END, NIGHT_START


class VtcFareEstimate(models.TransientModel):
    """Compare le prix d'un trajet dans chaque catégorie, sans créer de course."""
    _name = 'vtc.fare.estimate'
    _description = 'Estimation de prix'

    client_id = fields.Many2one('vtc.client', 'Client', help='Facultatif : applique sa remise de fidélité.')
    zone_id = fields.Many2one('vtc.zone', 'Départ')
    dropoff_zone_id = fields.Many2one('vtc.zone', 'Arrivée')
    distance_km = fields.Float('Distance (km)', digits=(10, 1), compute='_compute_trip', store=True, readonly=False)
    duration_min = fields.Float('Durée (min)', digits=(10, 1), compute='_compute_trip', store=True, readonly=False)
    date = fields.Datetime('Date du trajet', default=fields.Datetime.now, required=True)
    passenger_count = fields.Integer('Passagers', default=1, required=True)
    is_night = fields.Boolean('Tarif de nuit', compute='_compute_lines')
    line_ids = fields.One2many('vtc.fare.estimate.line', 'estimate_id', 'Prix', compute='_compute_lines')
    category_id = fields.Many2one('vtc.category', 'Catégorie choisie',
                                  domain="[('seats', '>=', passenger_count)]")

    @api.depends('zone_id', 'dropoff_zone_id')
    def _compute_trip(self):
        for w in self:
            distance, duration = w.zone_id._estimate_trip(w.dropoff_zone_id)
            w.distance_km = distance or w.distance_km
            w.duration_min = duration or w.duration_min

    @api.depends('distance_km', 'duration_min', 'date', 'passenger_count', 'client_id')
    def _compute_lines(self):
        for w in self:
            hour = pytz.utc.localize(w.date).astimezone(TUNIS_TZ).hour if w.date else 12
            w.is_night = hour >= NIGHT_START or hour < NIGHT_END
            lines = [Command.clear()]
            if w.distance_km > 0:
                rate = w.client_id._get_loyalty_rate() if w.client_id else 0.0
                for cat in self.env['vtc.category'].search([('seats', '>=', w.passenger_count)]):
                    gross = cat.compute_fare(w.distance_km, w.duration_min, w.is_night)
                    lines.append(Command.create({
                        'category_id': cat.id,
                        'available_count': cat.available_vehicle_count,
                        'price': round(gross * (1 - rate / 100.0), 3),
                    }))
            w.line_ids = lines

    def action_create_ride(self):
        self.ensure_one()
        if not self.category_id:
            raise UserError(_('Choisissez une catégorie pour créer la course.'))
        scheduled = self.date > fields.Datetime.now()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Nouvelle course'),
            'res_model': 'vtc.ride',
            'views': [(False, 'form')],
            'context': {
                'default_client_id': self.client_id.id,
                'default_category_id': self.category_id.id,
                'default_zone_id': self.zone_id.id,
                'default_dropoff_zone_id': self.dropoff_zone_id.id,
                'default_destination': self.dropoff_zone_id.name,
                'default_pickup': self.zone_id.name,
                'default_distance_km': self.distance_km,
                'default_duration_min': self.duration_min,
                'default_passenger_count': self.passenger_count,
                'default_booking_type': 'scheduled' if scheduled else 'now',
                'default_scheduled_date': fields.Datetime.to_string(self.date) if scheduled else False,
            },
        }


class VtcFareEstimateLine(models.TransientModel):
    _name = 'vtc.fare.estimate.line'
    _description = 'Prix estimé par catégorie'

    estimate_id = fields.Many2one('vtc.fare.estimate', ondelete='cascade')
    category_id = fields.Many2one('vtc.category', 'Catégorie')
    description = fields.Char(related='category_id.description')
    seats = fields.Integer(related='category_id.seats')
    available_count = fields.Integer('Véhicules disponibles')
    price = fields.Float('Prix estimé (TND)', digits=(10, 3))
