from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class VtcComplaint(models.Model):
    """Réclamation d'un client, liée ou non à une course."""
    _name = 'vtc.complaint'
    _description = 'Réclamation'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'priority desc, id desc'

    name = fields.Char('Référence', default='Nouveau', readonly=True, copy=False)
    client_id = fields.Many2one('vtc.client', 'Client', required=True, tracking=True)
    ride_id = fields.Many2one('vtc.ride', 'Course concernée', domain="[('client_id', '=?', client_id)]")
    driver_id = fields.Many2one(related='ride_id.driver_id', string='Chauffeur', store=True)
    category = fields.Selection([
        ('late', 'Retard'),
        ('behaviour', 'Comportement du chauffeur'),
        ('driving', 'Conduite dangereuse'),
        ('price', 'Prix contesté'),
        ('vehicle', 'État du véhicule'),
        ('lost', 'Objet perdu'),
        ('other', 'Autre'),
    ], 'Motif', required=True, default='late', tracking=True)
    priority = fields.Selection([('0', 'Normale'), ('1', 'Urgente')], 'Priorité', default='0')
    description = fields.Text('Description', required=True)
    user_id = fields.Many2one('res.users', 'Traitée par', default=lambda self: self.env.user, tracking=True)
    resolution = fields.Text('Réponse apportée')
    refund_amount = fields.Float('Geste commercial (TND)', digits=(10, 3), copy=False,
                                 help='Montant crédité sur le portefeuille du client à la clôture.')
    date_resolved = fields.Datetime('Résolue le', readonly=True, copy=False)
    state = fields.Selection([
        ('new', 'Nouvelle'),
        ('in_progress', 'En traitement'),
        ('resolved', 'Résolue'),
    ], 'Statut', default='new', required=True, tracking=True, copy=False, group_expand='_expand_states')

    _sql_constraints = [
        ('refund_positive', 'CHECK(refund_amount >= 0)', 'Le geste commercial doit être positif.'),
    ]

    @api.model
    def _expand_states(self, states, domain, order=None):
        return [key for key, _label in self._fields['state'].selection]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'Nouveau') == 'Nouveau':
                vals['name'] = self.env['ir.sequence'].next_by_code('vtc.complaint') or 'Nouveau'
        return super().create(vals_list)

    @api.constrains('ride_id', 'client_id')
    def _check_ride_client(self):
        for c in self.filtered('ride_id'):
            if c.ride_id.client_id != c.client_id:
                raise ValidationError(_("La course %s n'appartient pas à ce client.", c.ride_id.name))

    @api.onchange('ride_id')
    def _onchange_ride(self):
        if self.ride_id:
            self.client_id = self.ride_id.client_id

    def action_start(self):
        self.filtered(lambda c: c.state == 'new').write({'state': 'in_progress', 'user_id': self.env.uid})

    def action_resolve(self):
        for c in self:
            if c.state == 'resolved':
                raise UserError(_('Cette réclamation est déjà résolue.'))
            if not c.resolution:
                raise UserError(_('Indiquez la « Réponse apportée » avant de clôturer.'))
            if c.refund_amount:
                if not self.env.user.has_group('vtc_management.group_vtc_manager'):
                    raise UserError(_('Seul un administrateur peut accorder un geste commercial.'))
                self.env['vtc.wallet.move'].create({
                    'client_id': c.client_id.id, 'move_type': 'refund', 'amount': c.refund_amount,
                    'ride_id': c.ride_id.id, 'note': _('Geste commercial %s', c.name),
                })
            c.write({'state': 'resolved', 'date_resolved': fields.Datetime.now()})
