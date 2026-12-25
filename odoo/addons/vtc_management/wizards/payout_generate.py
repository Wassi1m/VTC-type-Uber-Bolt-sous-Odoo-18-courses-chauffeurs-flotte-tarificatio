from dateutil.relativedelta import relativedelta

from odoo import _, fields, models
from odoo.exceptions import UserError


class VtcPayoutGenerate(models.TransientModel):
    """Prépare en une fois les versements de tous les chauffeurs."""
    _name = 'vtc.payout.generate'
    _description = 'Préparation des versements'

    date_from = fields.Date('Du', required=True,
                            default=lambda self: fields.Date.context_today(self) - relativedelta(days=6))
    date_to = fields.Date('Au', required=True, default=fields.Date.context_today)
    driver_ids = fields.Many2many('vtc.driver', string='Chauffeurs', help='Vide = tous les chauffeurs')

    def action_generate(self):
        self.ensure_one()
        Payout = self.env['vtc.payout']
        domain = Payout._get_unsettled_domain(self.date_from, self.date_to)
        if self.driver_ids:
            domain.append(('driver_id', 'in', self.driver_ids.ids))
        drivers = self.env['vtc.ride'].search(domain).driver_id
        if not drivers:
            raise UserError(_('Aucune course à régler sur cette période : tout est déjà à jour.'))
        payouts = Payout.create([
            {'driver_id': driver.id, 'date_from': self.date_from, 'date_to': self.date_to} for driver in drivers
        ])
        action = self.env['ir.actions.act_window']._for_xml_id('vtc_management.action_vtc_payout')
        action.update({'domain': [('id', 'in', payouts.ids)], 'context': {}})
        return action
