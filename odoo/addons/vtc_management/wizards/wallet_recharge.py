from odoo import _, fields, models
from odoo.exceptions import UserError


class VtcWalletRecharge(models.TransientModel):
    _name = 'vtc.wallet.recharge'
    _description = 'Recharge du portefeuille client'

    client_id = fields.Many2one('vtc.client', 'Client', required=True)
    balance = fields.Float(related='client_id.wallet_balance', string='Solde actuel (TND)')
    amount = fields.Float('Montant à ajouter (TND)', default=20.0, digits=(10, 3), required=True)
    method = fields.Selection([
        ('cash', 'Espèces'), ('card', 'Carte bancaire'), ('transfer', 'Virement'),
    ], 'Reçu par', default='cash', required=True)

    def action_confirm(self):
        self.ensure_one()
        if self.amount <= 0:
            raise UserError(_('Le montant de la recharge doit être positif.'))
        label = dict(self._fields['method'].selection)[self.method]
        self.env['vtc.wallet.move'].create({
            'client_id': self.client_id.id, 'move_type': 'recharge', 'amount': self.amount,
            'note': _('Recharge (%s)', label),
        })
        return {'type': 'ir.actions.act_window_close'}
