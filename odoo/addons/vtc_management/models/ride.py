from urllib.parse import quote_plus

import pytz

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

TUNIS_TZ = pytz.timezone('Africa/Tunis')
NIGHT_START, NIGHT_END = 21, 5          # tarif de nuit : 21h00 -> 05h00
ACTIVE_STATES = ('accepted', 'in_progress')


class VtcRide(models.Model):
    _name = 'vtc.ride'
    _description = 'Course'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'request_date desc, id desc'

    name = fields.Char('Référence', default='Nouveau', readonly=True, copy=False)
    client_id = fields.Many2one('vtc.client', 'Client', required=True, tracking=True)
    category_id = fields.Many2one('vtc.category', 'Catégorie', required=True, tracking=True)
    driver_id = fields.Many2one('vtc.driver', 'Chauffeur', tracking=True,
                                domain="[('state', '=', 'online')]")
    vehicle_id = fields.Many2one('vtc.vehicle', 'Véhicule', tracking=True,
                                 domain="[('driver_id', '=', driver_id), ('category_id', '=', category_id)]")
    passenger_count = fields.Integer('Passagers', default=1)
    pickup = fields.Char('Adresse de départ', required=True)
    destination = fields.Char('Destination', required=True)
    zone_id = fields.Many2one('vtc.zone', 'Zone de départ')
    dropoff_zone_id = fields.Many2one('vtc.zone', "Zone d'arrivée")
    distance_km = fields.Float('Distance (km)', digits=(10, 1))
    duration_min = fields.Float('Durée (min)', digits=(10, 1))
    request_date = fields.Datetime('Demandée le', default=fields.Datetime.now, required=True)
    start_date = fields.Datetime('Début', readonly=True)
    end_date = fields.Datetime('Fin', readonly=True)
    is_night = fields.Boolean('Tarif de nuit', compute='_compute_is_night', store=True)
    price = fields.Float('Prix (TND)', compute='_compute_price', store=True, digits=(10, 3), tracking=True)
    commission_rate = fields.Float('Commission (%)', compute='_compute_commission_rate',
                                   store=True, readonly=False)
    commission_amount = fields.Float('Commission plateforme', compute='_compute_amounts',
                                     store=True, digits=(10, 3))
    driver_amount = fields.Float('Part chauffeur', compute='_compute_amounts', store=True, digits=(10, 3))
    payment_method = fields.Selection([
        ('cash', 'Espèces'), ('card', 'Carte bancaire'), ('wallet', 'Portefeuille'),
    ], default='cash', string='Paiement', required=True)
    rating = fields.Selection([(str(i), str(i)) for i in range(1, 6)], 'Note client')
    feedback = fields.Text('Commentaire du client')
    cancel_reason = fields.Char("Motif d'annulation", tracking=True)
    state = fields.Selection([
        ('requested', 'Demandée'),
        ('accepted', 'Acceptée'),
        ('in_progress', 'En cours'),
        ('done', 'Terminée'),
        ('cancelled', 'Annulée'),
    ], default='requested', string='Statut', required=True, tracking=True, group_expand='_expand_states')

    @api.model
    def _expand_states(self, states, domain, order=None):
        return [key for key, _label in self._fields['state'].selection]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'Nouveau') == 'Nouveau':
                vals['name'] = self.env['ir.sequence'].next_by_code('vtc.ride') or 'Nouveau'
        return super().create(vals_list)

    # ------------------------------------------------------------------
    # Calculs
    # ------------------------------------------------------------------
    @api.depends('request_date')
    def _compute_is_night(self):
        for r in self:
            if not r.request_date:
                r.is_night = False
                continue
            hour = pytz.utc.localize(r.request_date).astimezone(TUNIS_TZ).hour
            r.is_night = hour >= NIGHT_START or hour < NIGHT_END

    # Le prix ne dépend volontairement PAS des champs tarifaires de la catégorie :
    # une modification de la grille tarifaire ne doit pas réécrire l'historique.
    @api.depends('category_id', 'distance_km', 'duration_min', 'is_night')
    def _compute_price(self):
        for r in self:
            if not r.category_id:
                r.price = 0.0
                continue
            r.price = r.category_id.compute_fare(r.distance_km, r.duration_min, r.is_night)

    @api.depends('driver_id')
    def _compute_commission_rate(self):
        for r in self:
            r.commission_rate = r.driver_id.commission_rate if r.driver_id else 0.0

    @api.depends('price', 'commission_rate')
    def _compute_amounts(self):
        for r in self:
            r.commission_amount = round(r.price * r.commission_rate / 100.0, 3)
            r.driver_amount = r.price - r.commission_amount

    # ------------------------------------------------------------------
    # Contraintes
    # ------------------------------------------------------------------
    @api.constrains('distance_km', 'duration_min', 'passenger_count')
    def _check_positive(self):
        for r in self:
            if r.distance_km < 0 or r.duration_min < 0:
                raise ValidationError(_('Distance et durée doivent être positives.'))
            if r.passenger_count < 1:
                raise ValidationError(_('Une course doit compter au moins un passager.'))

    @api.constrains('passenger_count', 'category_id')
    def _check_seats(self):
        for r in self:
            if r.passenger_count > r.category_id.seats:
                raise ValidationError(_(
                    'La catégorie %(cat)s ne propose que %(seats)s places.',
                    cat=r.category_id.name, seats=r.category_id.seats))

    @api.constrains('vehicle_id', 'driver_id', 'category_id')
    def _check_vehicle(self):
        for r in self.filtered('vehicle_id'):
            if r.vehicle_id.driver_id != r.driver_id:
                raise ValidationError(_("Le véhicule %s n'appartient pas au chauffeur choisi.",
                                        r.vehicle_id.display_label))
            if r.vehicle_id.category_id != r.category_id:
                raise ValidationError(_("Le véhicule %s ne correspond pas à la catégorie demandée.",
                                        r.vehicle_id.display_label))

    @api.constrains('driver_id', 'state')
    def _check_driver_single_active_ride(self):
        for r in self.filtered(lambda x: x.driver_id and x.state in ACTIVE_STATES):
            if self.search_count([('driver_id', '=', r.driver_id.id),
                                  ('state', 'in', ACTIVE_STATES),
                                  ('id', '!=', r.id)]):
                raise ValidationError(_('%s a déjà une course en cours.', r.driver_id.name))

    @api.constrains('rating', 'state')
    def _check_rating(self):
        for r in self:
            if r.rating and r.state != 'done':
                raise ValidationError(_('Seule une course terminée peut être notée.'))

    # ------------------------------------------------------------------
    # Onchange
    # ------------------------------------------------------------------
    @api.onchange('driver_id', 'category_id')
    def _onchange_driver(self):
        if self.vehicle_id and (self.vehicle_id.driver_id != self.driver_id
                                or self.vehicle_id.category_id != self.category_id):
            self.vehicle_id = False
        if self.driver_id and not self.vehicle_id:
            vehicles = self.driver_id.vehicle_ids.filtered(
                lambda v: v.state == 'available' and v.category_id == self.category_id)
            self.vehicle_id = vehicles[:1]

    # ------------------------------------------------------------------
    # Affectation automatique (dispatch)
    # ------------------------------------------------------------------
    def _find_best_vehicle(self):
        """Retourne le meilleur véhicule (et donc chauffeur) pour cette course.

        Candidats : véhicules disponibles de la bonne catégorie, documents à jour,
        dont le chauffeur est en ligne avec un permis valide.
        Ordre de priorité :
          1. chauffeur présent dans la zone de départ ;
          2. meilleure note moyenne ;
          3. moins de courses réalisées (répartition équitable de la charge).
        """
        self.ensure_one()
        candidates = self.env['vtc.vehicle'].search([
            ('category_id', '=', self.category_id.id),
            ('state', '=', 'available'),
            ('driver_id.state', '=', 'online'),
        ]).filtered(lambda v: v.documents_valid and v.driver_id.license_valid)
        if not candidates:
            return self.env['vtc.vehicle']

        def priority(vehicle):
            driver = vehicle.driver_id
            same_zone = bool(self.zone_id) and driver.zone_id == self.zone_id
            return (0 if same_zone else 1, -driver.rating, driver.ride_count, vehicle.id)

        return candidates.sorted(key=priority)[:1]

    def action_auto_assign(self):
        self._ensure_state('requested')
        for r in self:
            vehicle = r._find_best_vehicle()
            if not vehicle:
                raise UserError(_('Aucun chauffeur disponible pour la catégorie %s.', r.category_id.name))
            r.write({'driver_id': vehicle.driver_id.id, 'vehicle_id': vehicle.id})
            r.action_accept()
        return True

    # ------------------------------------------------------------------
    # Cycle de vie de la course
    # ------------------------------------------------------------------
    def _ensure_state(self, *states):
        labels = dict(self._fields['state'].selection)
        for r in self:
            if r.state not in states:
                raise UserError(_('Action impossible : la course %(ride)s est à l’état « %(state)s ».',
                                  ride=r.name, state=labels[r.state]))

    def action_accept(self):
        self._ensure_state('requested')
        for r in self:
            if not r.driver_id or not r.vehicle_id:
                raise UserError(_('Choisissez un chauffeur et un véhicule.'))
            r.driver_id._check_can_work()
            if r.driver_id.state != 'online':
                raise UserError(_("Le chauffeur %s n'est pas disponible.", r.driver_id.name))
            if r.vehicle_id.state != 'available':
                raise UserError(_("Le véhicule n'est pas disponible."))
            if not r.vehicle_id.documents_valid:
                raise UserError(_('Assurance ou visite technique expirée pour %s.', r.vehicle_id.display_label))
            r.state = 'accepted'
            r.driver_id.state = 'busy'
            r.message_post(body=_('Course acceptée par %s.', r.driver_id.name))

    def action_start(self):
        self._ensure_state('accepted')
        for r in self:
            r.write({'state': 'in_progress', 'start_date': fields.Datetime.now()})
            r.vehicle_id.state = 'on_ride'

    def action_finish(self):
        self._ensure_state('in_progress')
        now = fields.Datetime.now()
        for r in self:
            vals = {'state': 'done', 'end_date': now}
            if not r.duration_min and r.start_date:
                vals['duration_min'] = round((now - r.start_date).total_seconds() / 60.0, 1)
            r.write(vals)
            r.vehicle_id.state = 'available'
            r.driver_id.write({'state': 'online', 'zone_id': (r.dropoff_zone_id or r.driver_id.zone_id).id})

    def action_cancel(self):
        for r in self:
            if r.state in ('done', 'cancelled'):
                raise UserError(_("Impossible d'annuler une course terminée ou déjà annulée."))
            if r.vehicle_id.state == 'on_ride':
                r.vehicle_id.state = 'available'
            if r.state in ACTIVE_STATES and r.driver_id.state == 'busy':
                r.driver_id.state = 'online'
            r.state = 'cancelled'

    def action_open_route(self):
        """Ouvre l'itinéraire départ -> destination dans Google Maps."""
        self.ensure_one()
        url = ('https://www.google.com/maps/dir/?api=1&travelmode=driving'
               f'&origin={quote_plus(self.pickup or "")}&destination={quote_plus(self.destination or "")}')
        return {'type': 'ir.actions.act_url', 'url': url, 'target': 'new'}
