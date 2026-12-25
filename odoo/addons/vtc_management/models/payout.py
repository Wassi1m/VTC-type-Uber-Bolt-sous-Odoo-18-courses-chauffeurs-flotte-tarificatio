from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from .common import local_day_start_utc


class VtcPayout(models.Model):
    """Règlement périodique entre la plateforme et un chauffeur.

    * Course payée par carte ou portefeuille : la plateforme a encaissé, elle doit
      la part chauffeur.
    * Course payée en espèces : le chauffeur a encaissé, il doit la commission.
    """
    _name = 'vtc.payout'
    _description = 'Versement chauffeur'
    _inherit = ['mail.thread']
    _order = 'date_to desc, id desc'

    name = fields.Char('Référence', default='Nouveau', readonly=True, copy=False)
    driver_id = fields.Many2one('vtc.driver', 'Chauffeur', required=True, tracking=True, ondelete='restrict')
    date_from = fields.Date('Du', required=True,
                            default=lambda self: fields.Date.context_today(self) - relativedelta(days=6))
    date_to = fields.Date('Au', required=True, default=fields.Date.context_today)
    ride_ids = fields.One2many('vtc.ride', 'payout_id', 'Courses réglées')
    ride_count = fields.Integer('Nb courses', compute='_compute_totals', store=True)
    gross_total = fields.Float('Total des courses', compute='_compute_totals', store=True, digits=(10, 3))
    commission_total = fields.Float('Commission plateforme', compute='_compute_totals', store=True, digits=(10, 3))
    cash_total = fields.Float('Encaissé par le chauffeur (espèces)', compute='_compute_totals',
                              store=True, digits=(10, 3))
    online_total = fields.Float('Encaissé par la plateforme (carte, portefeuille)', compute='_compute_totals',
                                store=True, digits=(10, 3))
    net_amount = fields.Float('Solde net', compute='_compute_totals', store=True, digits=(10, 3), tracking=True,
                              help='Positif : la plateforme verse au chauffeur. '
                                   'Négatif : le chauffeur verse à la plateforme.')
    amount_due = fields.Float('Montant à régler', compute='_compute_direction', digits=(10, 3))
    direction = fields.Selection([
        ('to_driver', 'À verser au chauffeur'),
        ('from_driver', 'À recevoir du chauffeur'),
        ('none', 'Rien à régler'),
    ], 'Sens', compute='_compute_direction')
    payment_method = fields.Selection([('transfer', 'Virement'), ('cash', 'Espèces')],
                                      'Mode de règlement', default='transfer', required=True)
    payment_date = fields.Date('Réglé le', readonly=True, copy=False)
    state = fields.Selection([('draft', 'À régler'), ('paid', 'Réglé')],
                             'Statut', default='draft', required=True, tracking=True, copy=False)

    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        for p in self:
            if p.date_to < p.date_from:
                raise ValidationError(_('La fin de la période doit être postérieure au début.'))

    @api.depends('ride_ids.price', 'ride_ids.commission_amount', 'ride_ids.payment_method')
    def _compute_totals(self):
        for p in self:
            cash = p.ride_ids.filtered(lambda r: r.payment_method == 'cash')
            p.ride_count = len(p.ride_ids)
            p.gross_total = sum(p.ride_ids.mapped('price'))
            p.commission_total = sum(p.ride_ids.mapped('commission_amount'))
            p.cash_total = sum(cash.mapped('price'))
            p.online_total = p.gross_total - p.cash_total
            p.net_amount = round(sum(p.ride_ids.mapped('driver_balance')), 3)

    @api.depends('net_amount')
    def _compute_direction(self):
        for p in self:
            p.amount_due = abs(p.net_amount)
            p.direction = ('to_driver' if p.net_amount > 0 else 'from_driver' if p.net_amount < 0 else 'none')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'Nouveau') == 'Nouveau':
                vals['name'] = self.env['ir.sequence'].next_by_code('vtc.payout') or 'Nouveau'
        payouts = super().create(vals_list)
        payouts.action_load_rides()
        return payouts

    def write(self, vals):
        if {'driver_id', 'date_from', 'date_to'} & vals.keys():
            if self.filtered(lambda p: p.state == 'paid'):
                raise UserError(_('Un versement réglé ne peut plus être modifié.'))
            res = super().write(vals)
            self.action_load_rides()
            return res
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_except_paid(self):
        if self.filtered(lambda p: p.state == 'paid'):
            raise UserError(_('Un versement réglé ne peut pas être supprimé.'))

    @api.model
    def _get_unsettled_domain(self, date_from, date_to):
        """Courses terminées de la période qui ne figurent dans aucun versement."""
        return [
            ('state', '=', 'done'), ('payout_id', '=', False), ('driver_id', '!=', False),
            ('planned_date', '>=', local_day_start_utc(date_from)),
            ('planned_date', '<', local_day_start_utc(date_to + timedelta(days=1))),
        ]

    def action_load_rides(self):
        """(Re)charge les courses du chauffeur sur la période."""
        for p in self:
            if p.state != 'draft':
                raise UserError(_('Un versement réglé ne peut plus être modifié.'))
            p.ride_ids.write({'payout_id': False})
            rides = self.env['vtc.ride'].search(
                self._get_unsettled_domain(p.date_from, p.date_to) + [('driver_id', '=', p.driver_id.id)])
            rides.write({'payout_id': p.id})

    def action_pay(self):
        for p in self:
            if p.state == 'paid':
                raise UserError(_('Le versement %s est déjà réglé.', p.name))
            if not p.ride_ids:
                raise UserError(_('Aucune course à régler sur cette période.'))
        self.write({'state': 'paid', 'payment_date': fields.Date.context_today(self)})
