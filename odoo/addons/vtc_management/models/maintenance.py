from odoo import _, api, fields, models
from odoo.exceptions import UserError

# Types d'entretien qui renouvellent un document du véhicule
RENEWALS = {'inspection': 'inspection_expiry', 'insurance': 'insurance_expiry'}


class VtcMaintenance(models.Model):
    """Entretien, réparation ou renouvellement de document d'un véhicule."""
    _name = 'vtc.maintenance'
    _description = 'Entretien'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_planned desc, id desc'

    name = fields.Char('Référence', default='Nouveau', readonly=True, copy=False)
    vehicle_id = fields.Many2one('vtc.vehicle', 'Véhicule', required=True, tracking=True, ondelete='cascade')
    maintenance_type = fields.Selection([
        ('oil', 'Vidange'),
        ('tires', 'Pneus'),
        ('brakes', 'Freins'),
        ('repair', 'Réparation'),
        ('cleaning', 'Nettoyage'),
        ('inspection', 'Visite technique'),
        ('insurance', 'Assurance'),
        ('other', 'Autre'),
    ], 'Type', required=True, default='oil', tracking=True)
    date_planned = fields.Date('Date prévue', required=True, default=fields.Date.context_today, tracking=True)
    date_done = fields.Date('Terminé le', readonly=True, copy=False)
    garage = fields.Char('Garage / prestataire')
    odometer = fields.Integer('Kilométrage')
    cost = fields.Float('Coût (TND)', digits=(10, 3), tracking=True)
    new_expiry = fields.Date('Nouvelle échéance', copy=False,
                             help="Nouvelle date de fin d'assurance ou de prochaine visite technique. "
                                  'Elle est reportée sur la fiche du véhicule à la clôture.')
    note = fields.Text('Remarques')
    is_late = fields.Boolean('En retard', compute='_compute_is_late')
    state = fields.Selection([
        ('planned', 'Planifié'),
        ('in_progress', 'Au garage'),
        ('done', 'Terminé'),
        ('cancelled', 'Annulé'),
    ], 'Statut', default='planned', required=True, tracking=True, copy=False, group_expand='_expand_states')

    _sql_constraints = [
        ('cost_positive', 'CHECK(cost >= 0 AND odometer >= 0)', 'Le coût et le kilométrage doivent être positifs.'),
    ]

    @api.model
    def _expand_states(self, states, domain, order=None):
        return [key for key, _label in self._fields['state'].selection]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'Nouveau') == 'Nouveau':
                vals['name'] = self.env['ir.sequence'].next_by_code('vtc.maintenance') or 'Nouveau'
        return super().create(vals_list)

    @api.depends('date_planned', 'state')
    def _compute_is_late(self):
        today = fields.Date.context_today(self)
        for m in self:
            m.is_late = bool(m.state == 'planned' and m.date_planned and m.date_planned < today)

    def _ensure_state(self, *states):
        if self.filtered(lambda m: m.state not in states):
            raise UserError(_("Action impossible dans l'état actuel de cet entretien."))

    def action_start(self):
        """Le véhicule entre au garage : il n'est plus proposé aux clients."""
        self._ensure_state('planned')
        self.vehicle_id.action_set_maintenance()
        self.write({'state': 'in_progress'})

    def action_done(self):
        """Clôture : reporte la nouvelle échéance et remet le véhicule en service."""
        self._ensure_state('planned', 'in_progress')
        for m in self:
            expiry_field = RENEWALS.get(m.maintenance_type)
            if expiry_field:
                if not m.new_expiry:
                    raise UserError(_('Renseignez la « Nouvelle échéance » avant de terminer.'))
                m.vehicle_id[expiry_field] = m.new_expiry
            was_in_garage = m.state == 'in_progress'
            m.write({'state': 'done', 'date_done': fields.Date.context_today(m)})
            if was_in_garage:
                m._release_vehicle()

    def action_cancel(self):
        self._ensure_state('planned', 'in_progress')
        for m in self:
            was_in_garage = m.state == 'in_progress'
            m.state = 'cancelled'
            if was_in_garage:
                m._release_vehicle()

    def _release_vehicle(self):
        """Remet le véhicule en service s'il n'a pas un autre entretien en cours."""
        for vehicle in self.vehicle_id.filtered(lambda v: v.state == 'maintenance'):
            if not self.search_count([('vehicle_id', '=', vehicle.id), ('state', '=', 'in_progress')]):
                vehicle.action_set_available()
