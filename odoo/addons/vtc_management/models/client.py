import re

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$')

# Fidélité : (niveau, dépenses minimum en TND, remise en %), du plus haut au plus bas
LOYALTY_LEVELS = [('gold', 300.0, 10.0), ('silver', 100.0, 5.0), ('bronze', 0.0, 0.0)]


class VtcClient(models.Model):
    _name = 'vtc.client'
    _description = 'Client'
    _inherit = ['mail.thread']
    _order = 'name'

    name = fields.Char('Nom', required=True, tracking=True)
    phone = fields.Char('Téléphone', required=True, tracking=True)
    email = fields.Char('Email')
    image = fields.Image('Photo', max_width=256, max_height=256)
    favorite_address = fields.Char('Adresse favorite')
    favorite_zone_id = fields.Many2one('vtc.zone', 'Zone favorite')
    active = fields.Boolean(default=True)
    ride_ids = fields.One2many('vtc.ride', 'client_id', 'Courses')
    ride_count = fields.Integer(compute='_compute_stats', string='Nb courses')
    total_spent = fields.Float(compute='_compute_stats', string='Total dépensé (TND)', digits=(10, 3))
    last_ride_date = fields.Datetime(compute='_compute_stats', string='Dernière course')
    loyalty_points = fields.Integer('Points de fidélité', compute='_compute_stats', help='1 TND dépensé = 1 point')
    loyalty_level = fields.Selection([
        ('bronze', 'Bronze'), ('silver', 'Argent'), ('gold', 'Or'),
    ], 'Niveau', compute='_compute_loyalty_level', store=True,
        help='Argent dès 100 TND dépensés (5 % de remise), Or dès 300 TND (10 % de remise).')
    wallet_move_ids = fields.One2many('vtc.wallet.move', 'client_id', 'Mouvements du portefeuille')
    wallet_balance = fields.Float('Portefeuille (TND)', compute='_compute_wallet_balance', digits=(10, 3))
    complaint_ids = fields.One2many('vtc.complaint', 'client_id', 'Réclamations')
    complaint_count = fields.Integer('Nb réclamations', compute='_compute_complaint_count')

    _sql_constraints = [
        ('phone_unique', 'unique(phone)', 'Ce numéro est déjà utilisé.'),
    ]

    @api.constrains('phone')
    def _check_phone(self):
        for c in self:
            if len(re.sub(r'\D', '', c.phone or '')) < 8:
                raise ValidationError(_('Le numéro de téléphone doit contenir au moins 8 chiffres.'))

    @api.constrains('email')
    def _check_email(self):
        for c in self:
            if c.email and not EMAIL_RE.match(c.email):
                raise ValidationError(_("L'adresse email « %s » n'est pas valide.", c.email))

    @api.depends('ride_ids.state', 'ride_ids.price', 'ride_ids.request_date')
    def _compute_stats(self):
        for c in self:
            done = c.ride_ids.filtered(lambda r: r.state == 'done')
            c.ride_count = len(done)
            c.total_spent = sum(done.mapped('price'))
            c.last_ride_date = max(done.mapped('request_date')) if done else False
            c.loyalty_points = int(c.total_spent)

    @api.depends('ride_ids.state', 'ride_ids.price')
    def _compute_loyalty_level(self):
        for c in self:
            spent = sum(c.ride_ids.filtered(lambda r: r.state == 'done').mapped('price'))
            c.loyalty_level = next(level for level, minimum, _rate in LOYALTY_LEVELS if spent >= minimum)

    def _get_loyalty_rate(self):
        """Remise (en %) accordée par le niveau de fidélité du client."""
        return next((rate for level, _min, rate in LOYALTY_LEVELS if level == self.loyalty_level), 0.0)

    @api.depends('wallet_move_ids.amount')
    def _compute_wallet_balance(self):
        for c in self:
            c.wallet_balance = round(sum(c.wallet_move_ids.mapped('amount')), 3)

    @api.depends('complaint_ids')
    def _compute_complaint_count(self):
        for c in self:
            c.complaint_count = len(c.complaint_ids)

    def action_new_ride(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Nouvelle course'),
            'res_model': 'vtc.ride',
            'views': [(False, 'form')],
            'context': {'default_client_id': self.id},
        }

    def action_view_complaints(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('vtc_management.action_vtc_complaint')
        action.update({'domain': [('client_id', '=', self.id)], 'context': {'default_client_id': self.id}})
        return action

    def action_view_rides(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('vtc_management.action_vtc_ride')
        action.update({
            'domain': [('client_id', '=', self.id)],
            'view_mode': 'list,form',
            'views': [(False, 'list'), (False, 'form')],
            'context': {'default_client_id': self.id},
        })
        return action
