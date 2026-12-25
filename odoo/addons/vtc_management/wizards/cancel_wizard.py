from odoo import _, fields, models
from odoo.exceptions import UserError


class VtcCancelWizard(models.TransientModel):
    _name = 'vtc.cancel.wizard'
    _description = "Annulation d'une course"

    ride_id = fields.Many2one('vtc.ride', 'Course', required=True, readonly=True)
    cancel_category = fields.Selection(
        lambda self: self.env['vtc.ride']._fields['cancel_category'].selection, 'Motif', required=True)
    cancel_reason = fields.Char('Précisions')

    def action_confirm(self):
        self.ensure_one()
        if self.cancel_category == 'other' and not self.cancel_reason:
            raise UserError(_('Précisez le motif « Autre ».'))
        self.ride_id.action_cancel()
        self.ride_id.write({'cancel_category': self.cancel_category, 'cancel_reason': self.cancel_reason})
        return {'type': 'ir.actions.act_window_close'}
