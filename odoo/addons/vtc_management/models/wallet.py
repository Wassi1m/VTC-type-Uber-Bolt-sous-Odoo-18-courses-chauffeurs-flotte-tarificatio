from odoo import fields, models


class VtcWalletMove(models.Model):
    """Mouvement du portefeuille d'un client (positif = crédit, négatif = débit)."""
    _name = 'vtc.wallet.move'
    _description = 'Mouvement de portefeuille'
    _order = 'date desc, id desc'
    _rec_name = 'note'

    client_id = fields.Many2one('vtc.client', 'Client', required=True, ondelete='restrict', index=True)
    date = fields.Datetime('Date', default=fields.Datetime.now, required=True)
    move_type = fields.Selection([
        ('recharge', 'Recharge'),
        ('payment', 'Paiement de course'),
        ('refund', 'Geste commercial'),
    ], 'Type', required=True)
    amount = fields.Float('Montant (TND)', required=True, digits=(10, 3))
    ride_id = fields.Many2one('vtc.ride', 'Course', ondelete='restrict')
    note = fields.Char('Libellé')

    _sql_constraints = [
        ('amount_sign',
         "CHECK((move_type = 'payment' AND amount < 0) OR (move_type != 'payment' AND amount > 0))",
         'Le montant doit être positif pour un crédit et négatif pour un paiement.'),
    ]
