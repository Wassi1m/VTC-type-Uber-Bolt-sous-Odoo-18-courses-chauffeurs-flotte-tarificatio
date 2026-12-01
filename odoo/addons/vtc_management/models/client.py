import re

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$')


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
    active = fields.Boolean(default=True)
    ride_ids = fields.One2many('vtc.ride', 'client_id', 'Courses')
    ride_count = fields.Integer(compute='_compute_stats', string='Nb courses')
    total_spent = fields.Float(compute='_compute_stats', string='Total dépensé (TND)', digits=(10, 3))
    last_ride_date = fields.Datetime(compute='_compute_stats', string='Dernière course')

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
