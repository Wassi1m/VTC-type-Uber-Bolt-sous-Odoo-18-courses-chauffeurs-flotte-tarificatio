from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from .common import DOCUMENT_STATUS, document_status


class VtcDriver(models.Model):
    _name = 'vtc.driver'
    _description = 'Chauffeur'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name'

    name = fields.Char('Nom', required=True, tracking=True)
    phone = fields.Char('Téléphone')
    email = fields.Char('Email')
    image = fields.Image('Photo', max_width=256, max_height=256)
    cin = fields.Char('N° CIN', size=8)
    license_number = fields.Char('N° permis')
    license_expiry = fields.Date('Expiration permis', tracking=True)
    license_valid = fields.Boolean('Permis valide', compute='_compute_license_valid')
    license_status = fields.Selection(DOCUMENT_STATUS, 'État du permis', compute='_compute_license_valid')
    zone_id = fields.Many2one('vtc.zone', 'Zone actuelle', tracking=True)
    vehicle_ids = fields.One2many('vtc.vehicle', 'driver_id', 'Véhicules')
    vehicle_count = fields.Integer('Nb véhicules', compute='_compute_vehicle_count')
    state = fields.Selection([
        ('online', 'En ligne'),
        ('busy', 'En course'),
        ('offline', 'Hors ligne'),
        ('suspended', 'Suspendu'),
    ], default='offline', string='Statut', required=True, tracking=True)
    commission_rate = fields.Float('Commission plateforme (%)', default=20.0, tracking=True)
    active = fields.Boolean(default=True)
    ride_ids = fields.One2many('vtc.ride', 'driver_id', 'Courses')
    ride_count = fields.Integer(compute='_compute_stats', string='Nb courses')
    total_revenue = fields.Float(compute='_compute_stats', string='CA total', digits=(10, 3))
    driver_earnings = fields.Float(compute='_compute_stats', string='Gains chauffeur', digits=(10, 3))
    rating = fields.Float(compute='_compute_stats', string='Note moyenne', digits=(2, 1))
    payout_ids = fields.One2many('vtc.payout', 'driver_id', 'Versements',
                                 groups='vtc_management.group_vtc_manager')
    balance_due = fields.Float('Solde à régler (TND)', compute='_compute_balance_due', digits=(10, 3),
                               groups='vtc_management.group_vtc_manager',
                               help='Courses terminées non encore réglées. Positif : à verser au chauffeur. '
                                    'Négatif : à recevoir du chauffeur.')
    complaint_ids = fields.One2many('vtc.complaint', 'driver_id', 'Réclamations')
    complaint_count = fields.Integer('Nb réclamations', compute='_compute_complaint_count')

    _sql_constraints = [
        ('cin_unique', 'unique(cin)', 'Ce numéro de CIN est déjà attribué à un autre chauffeur.'),
        ('commission_range', 'CHECK(commission_rate >= 0 AND commission_rate <= 100)',
         'La commission doit être comprise entre 0 et 100 %.'),
    ]

    @api.constrains('cin')
    def _check_cin(self):
        for d in self:
            if d.cin and not (d.cin.isdigit() and len(d.cin) == 8):
                raise ValidationError(_('Le numéro de CIN doit comporter exactement 8 chiffres.'))

    @api.depends('license_expiry')
    def _compute_license_valid(self):
        today = fields.Date.context_today(self)
        for d in self:
            d.license_valid = bool(d.license_expiry and d.license_expiry >= today)
            d.license_status = document_status([d.license_expiry], today) if d.license_expiry else 'expired'

    @api.depends('ride_ids.state', 'ride_ids.driver_balance', 'ride_ids.payout_id.state')
    def _compute_balance_due(self):
        for d in self:
            due = d.ride_ids.filtered(lambda r: r.state == 'done' and r.payout_id.state != 'paid')
            d.balance_due = round(sum(due.mapped('driver_balance')), 3)

    @api.depends('complaint_ids')
    def _compute_complaint_count(self):
        for d in self:
            d.complaint_count = len(d.complaint_ids)

    def _compute_vehicle_count(self):
        for d in self:
            d.vehicle_count = len(d.vehicle_ids)

    @api.depends('ride_ids.state', 'ride_ids.price', 'ride_ids.driver_amount', 'ride_ids.rating')
    def _compute_stats(self):
        for d in self:
            done = d.ride_ids.filtered(lambda r: r.state == 'done')
            rated = done.filtered(lambda r: int(r.rating or 0))
            d.ride_count = len(done)
            d.total_revenue = sum(done.mapped('price'))
            d.driver_earnings = sum(done.mapped('driver_amount'))
            d.rating = sum(int(r.rating) for r in rated) / len(rated) if rated else 0.0

    def _check_can_work(self):
        """Vérifie qu'un chauffeur a le droit de prendre des courses."""
        for d in self:
            if d.state == 'suspended':
                raise UserError(_('Le chauffeur %s est suspendu.', d.name))
            if not d.license_valid:
                raise UserError(_('Le permis de conduire de %s est expiré ou non renseigné.', d.name))

    # --- Actions ---
    def action_go_online(self):
        self._check_can_work()
        for d in self:
            if not d.vehicle_ids.filtered(lambda v: v.state == 'available'):
                raise UserError(_("%s n'a aucun véhicule disponible.", d.name))
        self.write({'state': 'online'})

    def action_go_offline(self):
        if self.filtered(lambda d: d.state == 'busy'):
            raise UserError(_('Un chauffeur en course ne peut pas se mettre hors ligne.'))
        self.write({'state': 'offline'})

    def action_suspend(self):
        if self.filtered(lambda d: d.state == 'busy'):
            raise UserError(_('Terminez ou annulez la course en cours avant de suspendre ce chauffeur.'))
        self.write({'state': 'suspended'})

    def action_reactivate(self):
        self.write({'state': 'offline'})

    def action_view_rides(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('vtc_management.action_vtc_ride')
        action.update({
            'domain': [('driver_id', '=', self.id)],
            'view_mode': 'list,form',
            'views': [(False, 'list'), (False, 'form')],
            'context': {},
        })
        return action

    def action_view_complaints(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('vtc_management.action_vtc_complaint')
        action.update({'domain': [('driver_id', '=', self.id)], 'context': {}})
        return action

    def action_view_payouts(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('vtc_management.action_vtc_payout')
        action.update({'domain': [('driver_id', '=', self.id)], 'context': {'default_driver_id': self.id}})
        return action
