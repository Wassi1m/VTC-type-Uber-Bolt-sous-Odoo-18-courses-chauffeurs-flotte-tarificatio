import logging
from datetime import timedelta
from urllib.parse import quote_plus

import pytz

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from .common import TUNIS_TZ

_logger = logging.getLogger(__name__)

NIGHT_START, NIGHT_END = 21, 5          # tarif de nuit : 21h00 -> 05h00
ACTIVE_STATES = ('accepted', 'in_progress')
AUTO_DISPATCH_MIN = 30                  # réservation : affectation automatique 30 min avant le départ
EARLY_ACCEPT_MIN = 60                   # réservation : affectation manuelle possible 60 min avant
URGENT_WAIT_MIN = 10                    # au-delà, une demande en attente est signalée comme urgente

# Une fois la course terminée, ces champs sont figés : ils ont servi au paiement et aux commissions.
LOCKED_FIELDS = {
    'client_id', 'category_id', 'driver_id', 'vehicle_id', 'booking_type', 'scheduled_date', 'request_date',
    'distance_km', 'duration_min', 'promo_id', 'commission_rate', 'payment_method',
}


class VtcRide(models.Model):
    _name = 'vtc.ride'
    _description = 'Course'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'request_date desc, id desc'
    _rec_names_search = ['name', 'client_id.name']

    name = fields.Char('Référence', default='Nouveau', readonly=True, copy=False)
    client_id = fields.Many2one('vtc.client', 'Client', required=True, tracking=True)
    category_id = fields.Many2one('vtc.category', 'Catégorie', required=True, tracking=True)
    driver_id = fields.Many2one('vtc.driver', 'Chauffeur', tracking=True)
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
    booking_type = fields.Selection([
        ('now', 'Départ immédiat'), ('scheduled', "Réservation à l'avance"),
    ], 'Quand ?', default='now', required=True, tracking=True)
    scheduled_date = fields.Datetime('Départ prévu le', tracking=True)
    planned_date = fields.Datetime('Départ', compute='_compute_planned_date', store=True, index=True)
    planned_end_date = fields.Datetime('Arrivée estimée', compute='_compute_planned_end_date', store=True)
    can_dispatch = fields.Boolean('Affectation possible', compute='_compute_timing')
    timing_label = fields.Char('Délai', compute='_compute_timing')
    is_urgent = fields.Boolean('Urgente', compute='_compute_timing')
    start_date = fields.Datetime('Début', readonly=True)
    end_date = fields.Datetime('Fin', readonly=True)
    is_night = fields.Boolean('Tarif de nuit', compute='_compute_is_night', store=True)
    promo_id = fields.Many2one('vtc.promo', 'Code promo', tracking=True, ondelete='restrict')
    gross_price = fields.Float('Prix avant remise', compute='_compute_gross_price', digits=(10, 3))
    discount_amount = fields.Float('Remise', compute='_compute_price', store=True, digits=(10, 3))
    discount_label = fields.Char('Origine de la remise', compute='_compute_price', store=True)
    price = fields.Float('Prix (TND)', compute='_compute_price', store=True, digits=(10, 3), tracking=True)
    commission_rate = fields.Float('Commission (%)', compute='_compute_commission_rate',
                                   store=True, readonly=False)
    commission_amount = fields.Float('Commission plateforme', compute='_compute_amounts',
                                     store=True, digits=(10, 3))
    driver_amount = fields.Float('Part chauffeur', compute='_compute_amounts', store=True, digits=(10, 3))
    driver_balance = fields.Float(
        'Solde chauffeur', compute='_compute_amounts', store=True, digits=(10, 3),
        help='Part chauffeur si la plateforme a encaissé, commission due (négatif) si le chauffeur a encaissé.')
    payout_id = fields.Many2one('vtc.payout', 'Versement', readonly=True, copy=False, index=True,
                                ondelete='set null', groups='vtc_management.group_vtc_manager')
    payment_method = fields.Selection([
        ('cash', 'Espèces'), ('card', 'Carte bancaire'), ('wallet', 'Portefeuille'),
    ], default='cash', string='Paiement', required=True)
    # Le widget « étoiles » d'Odoo réserve la première valeur à « aucune étoile » : d'où le '0'.
    rating = fields.Selection([('0', 'Non notée')] + [(str(i), f'{i}/5') for i in range(1, 6)],
                              'Note client', copy=False)
    feedback = fields.Text('Commentaire du client', copy=False)
    cancel_category = fields.Selection([
        ('no_show', 'Client injoignable ou absent'),
        ('client', "Le client a changé d'avis"),
        ('wait', "Temps d'attente trop long"),
        ('no_driver', 'Aucun chauffeur disponible'),
        ('driver', 'Problème côté chauffeur ou véhicule'),
        ('mistake', 'Erreur de saisie'),
        ('other', 'Autre'),
    ], "Motif d'annulation", tracking=True, copy=False)
    cancel_reason = fields.Char("Précisions sur l'annulation", tracking=True, copy=False)
    complaint_ids = fields.One2many('vtc.complaint', 'ride_id', 'Réclamations')
    complaint_count = fields.Integer('Nb réclamations', compute='_compute_complaint_count')
    state = fields.Selection([
        ('requested', 'Demandée'),
        ('accepted', 'Acceptée'),
        ('in_progress', 'En cours'),
        ('done', 'Terminée'),
        ('cancelled', 'Annulée'),
    ], default='requested', string='Statut', required=True, tracking=True, copy=False,
        group_expand='_expand_states')

    @api.model
    def _expand_states(self, states, domain, order=None):
        return [key for key, _label in self._fields['state'].selection]

    @api.depends('name', 'client_id.name')
    def _compute_display_name(self):
        """Le client en premier : plus parlant qu'une référence (calendrier, listes de choix)."""
        for r in self:
            r.display_name = f'{r.client_id.name} ({r.name})' if r.client_id else r.name

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'Nouveau') == 'Nouveau':
                vals['name'] = self.env['ir.sequence'].next_by_code('vtc.ride') or 'Nouveau'
        return super().create(vals_list)

    def write(self, vals):
        if LOCKED_FIELDS & vals.keys() and self.filtered(lambda r: r.state == 'done'):
            raise UserError(_('Une course terminée est figée : son trajet, son prix et son paiement '
                              'ne peuvent plus être modifiés.'))
        return super().write(vals)

    # ------------------------------------------------------------------
    # Calculs
    # ------------------------------------------------------------------
    @api.depends('booking_type', 'scheduled_date', 'request_date')
    def _compute_planned_date(self):
        for r in self:
            r.planned_date = (r.booking_type == 'scheduled' and r.scheduled_date) or r.request_date

    # Méthode séparée : déplacer une réservation dans le calendrier écrit la date de fin
    # sans bloquer le recalcul de la date de départ.
    @api.depends('planned_date', 'duration_min')
    def _compute_planned_end_date(self):
        for r in self:
            r.planned_end_date = r.planned_date and r.planned_date + timedelta(minutes=max(r.duration_min, 15))

    @api.depends('state', 'booking_type', 'planned_date')
    def _compute_timing(self):
        now = fields.Datetime.now()

        def human(minutes):
            if minutes < 60:
                return f'{minutes} min'
            if minutes < 48 * 60:
                return f'{minutes // 60} h {minutes % 60:02d}'
            return f'{minutes // (24 * 60)} jours'

        for r in self:
            r.can_dispatch = r.is_urgent = r.timing_label = False
            if r.state != 'requested' or not r.planned_date:
                continue
            delta = int((r.planned_date - now).total_seconds() // 60)
            r.can_dispatch = r.booking_type == 'now' or delta <= EARLY_ACCEPT_MIN
            if r.booking_type == 'scheduled' and delta > 0:
                r.timing_label = _('Départ dans %s', human(delta))
                r.is_urgent = delta <= AUTO_DISPATCH_MIN
            else:
                waiting = max(-delta, 0)
                r.timing_label = _('Attend depuis %s', human(waiting))
                r.is_urgent = r.booking_type == 'scheduled' or waiting >= URGENT_WAIT_MIN

    @api.depends('planned_date')
    def _compute_is_night(self):
        for r in self:
            if not r.planned_date:
                r.is_night = False
                continue
            hour = pytz.utc.localize(r.planned_date).astimezone(TUNIS_TZ).hour
            r.is_night = hour >= NIGHT_START or hour < NIGHT_END

    # Le prix ne dépend volontairement PAS des champs tarifaires de la catégorie :
    # une modification de la grille tarifaire ne doit pas réécrire l'historique.
    # Même principe pour le contenu du code promo et le niveau de fidélité du client.
    @api.depends('category_id', 'distance_km', 'duration_min', 'is_night', 'promo_id', 'client_id')
    def _compute_price(self):
        for r in self:
            gross = (r.category_id.compute_fare(r.distance_km, r.duration_min, r.is_night)
                     if r.category_id else 0.0)
            r.discount_amount, r.discount_label = r._get_best_discount(gross)
            r.price = round(gross - r.discount_amount, 3)

    def _get_best_discount(self, gross):
        """Meilleure remise entre code promo et fidélité (elles ne se cumulent pas)."""
        self.ensure_one()
        discounts = []
        if self.promo_id:
            discounts.append((self.promo_id._get_discount(gross), _('Code %s', self.promo_id.code)))
        if self.client_id and self.state != 'done':
            rate = self.client_id._get_loyalty_rate()
            level = dict(self.client_id._fields['loyalty_level'].selection).get(self.client_id.loyalty_level)
            discounts.append((round(gross * rate / 100.0, 3), _('Fidélité %(level)s (%(rate)g %%)',
                                                                level=level, rate=rate)))
        amount, label = max(discounts, key=lambda d: d[0], default=(0.0, False))
        return (amount, label) if amount else (0.0, False)

    @api.depends('price', 'discount_amount')
    def _compute_gross_price(self):
        for r in self:
            r.gross_price = r.price + r.discount_amount

    @api.depends('complaint_ids')
    def _compute_complaint_count(self):
        for r in self:
            r.complaint_count = len(r.complaint_ids)

    @api.depends('driver_id')
    def _compute_commission_rate(self):
        for r in self:
            r.commission_rate = r.driver_id.commission_rate if r.driver_id else 0.0

    @api.depends('price', 'commission_rate', 'payment_method')
    def _compute_amounts(self):
        for r in self:
            r.commission_amount = round(r.price * r.commission_rate / 100.0, 3)
            r.driver_amount = r.price - r.commission_amount
            r.driver_balance = -r.commission_amount if r.payment_method == 'cash' else r.driver_amount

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

    @api.constrains('booking_type', 'scheduled_date')
    def _check_scheduled_date(self):
        for r in self:
            if r.booking_type == 'scheduled' and not r.scheduled_date:
                raise ValidationError(_("Indiquez la date et l'heure de départ de la réservation."))

    @api.constrains('promo_id', 'client_id', 'category_id')
    def _check_promo(self):
        for r in self.filtered('promo_id'):
            r.promo_id._check_usable(r)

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
            if int(r.rating or 0) and r.state != 'done':
                raise ValidationError(_('Seule une course terminée peut être notée.'))

    # ------------------------------------------------------------------
    # Onchange
    # ------------------------------------------------------------------
    @api.onchange('client_id')
    def _onchange_client(self):
        if self.client_id and not self.pickup:
            self.pickup = self.client_id.favorite_address
            self.zone_id = self.zone_id or self.client_id.favorite_zone_id

    @api.onchange('zone_id', 'dropoff_zone_id')
    def _onchange_zones(self):
        distance, duration = self.zone_id._estimate_trip(self.dropoff_zone_id)
        if distance:
            self.distance_km, self.duration_min = distance, duration

    @api.onchange('driver_id', 'category_id')
    def _onchange_driver(self):
        if self.vehicle_id and (self.vehicle_id.driver_id != self.driver_id
                                or self.vehicle_id.category_id != self.category_id):
            self.vehicle_id = False
        if self.driver_id and not self.vehicle_id:
            vehicles = self.driver_id.vehicle_ids.filtered(
                lambda v: v.category_id == self.category_id and (
                    v.state == 'available' or (self.booking_type == 'scheduled' and v.state == 'on_ride')))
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
            r._check_not_too_early()
            vehicle = r._find_best_vehicle()
            if not vehicle:
                raise UserError(_('Aucun chauffeur disponible pour la catégorie %s.', r.category_id.name))
            r.write({'driver_id': vehicle.driver_id.id, 'vehicle_id': vehicle.id})
            r.action_accept()
        return True

    def _check_not_too_early(self):
        """Accepter une réservation trop tôt bloquerait le chauffeur jusqu'au départ."""
        self.ensure_one()
        if not self.can_dispatch:
            raise UserError(_(
                "Cette réservation est prévue plus tard. Un chauffeur sera affecté automatiquement "
                '%(auto)s minutes avant le départ, ou manuellement à partir de %(early)s minutes avant.',
                auto=AUTO_DISPATCH_MIN, early=EARLY_ACCEPT_MIN))

    @api.model
    def _cron_dispatch_scheduled(self):
        """Affecte un chauffeur aux réservations dont le départ approche."""
        now = fields.Datetime.now()
        rides = self.search([
            ('state', '=', 'requested'), ('booking_type', '=', 'scheduled'),
            ('planned_date', '<=', now + timedelta(minutes=AUTO_DISPATCH_MIN)),
            ('planned_date', '>=', now - timedelta(hours=2)),
        ], order='planned_date')
        for ride in rides:
            try:
                with self.env.cr.savepoint():
                    if ride.driver_id.state == 'online' and ride.vehicle_id.state == 'available':
                        ride.action_accept()        # le chauffeur présélectionné est libre
                    else:
                        ride.action_auto_assign()
            except UserError as error:
                _logger.info('Réservation %s non affectée : %s', ride.name, error)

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
            r._check_not_too_early()
            r._check_wallet()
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

    def _check_wallet(self):
        self.ensure_one()
        if self.payment_method == 'wallet' and self.client_id.wallet_balance < self.price:
            raise UserError(_(
                'Portefeuille insuffisant : %(client)s dispose de %(balance).3f TND pour une course à '
                '%(price).3f TND. Rechargez le portefeuille ou changez le mode de paiement.',
                client=self.client_id.name, balance=self.client_id.wallet_balance, price=self.price))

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
            if r.payment_method == 'wallet' and r.price:
                r._check_wallet()
                self.env['vtc.wallet.move'].create({
                    'client_id': r.client_id.id, 'move_type': 'payment', 'amount': -r.price,
                    'ride_id': r.id, 'note': _('Course %s', r.name),
                })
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

    def action_open_cancel(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Annuler la course %s', self.name),
            'res_model': 'vtc.cancel.wizard',
            'views': [(False, 'form')],
            'target': 'new',
            'context': {'default_ride_id': self.id},
        }

    def action_view_complaints(self):
        """Ouvre les réclamations de la course, ou un formulaire vierge s'il n'y en a pas."""
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('vtc_management.action_vtc_complaint')
        action.update({
            'domain': [('ride_id', '=', self.id)],
            'context': {'default_ride_id': self.id, 'default_client_id': self.client_id.id},
        })
        if not self.complaint_ids:
            action.update({'view_mode': 'form', 'views': [(False, 'form')]})
        return action

    def action_print_receipt(self):
        self._ensure_state('done')
        return self.env.ref('vtc_management.action_report_ride_receipt').report_action(self)

    def action_open_route(self):
        """Ouvre l'itinéraire départ -> destination dans Google Maps."""
        self.ensure_one()
        url = ('https://www.google.com/maps/dir/?api=1&travelmode=driving'
               f'&origin={quote_plus(self.pickup or "")}&destination={quote_plus(self.destination or "")}')
        return {'type': 'ir.actions.act_url', 'url': url, 'target': 'new'}
