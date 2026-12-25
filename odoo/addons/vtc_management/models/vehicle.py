from datetime import timedelta

from odoo import SUPERUSER_ID, _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from .common import DOCUMENT_STATUS, EXPIRY_WARNING_DAYS, document_status


class VtcVehicle(models.Model):
    _name = 'vtc.vehicle'
    _description = 'Véhicule'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'display_label'
    _order = 'plate'

    plate = fields.Char('Immatriculation', required=True, tracking=True)
    brand = fields.Char('Marque', required=True)
    model = fields.Char('Modèle', required=True)
    year = fields.Integer('Année')
    color = fields.Char('Couleur')
    image = fields.Image('Photo', max_width=512, max_height=512)
    category_id = fields.Many2one('vtc.category', 'Catégorie', required=True, tracking=True)
    seats = fields.Integer(related='category_id.seats', string='Places')
    driver_id = fields.Many2one('vtc.driver', 'Chauffeur', tracking=True, ondelete='set null')
    insurance_expiry = fields.Date("Fin d'assurance", tracking=True)
    inspection_expiry = fields.Date('Prochaine visite technique', tracking=True)
    documents_valid = fields.Boolean('Documents à jour', compute='_compute_documents_valid')
    document_status = fields.Selection(DOCUMENT_STATUS, 'État des documents', compute='_compute_documents_valid')
    odometer = fields.Integer('Kilométrage', compute='_compute_maintenance')
    maintenance_ids = fields.One2many('vtc.maintenance', 'vehicle_id', 'Entretiens')
    maintenance_count = fields.Integer('Nb entretiens', compute='_compute_maintenance')
    maintenance_cost = fields.Float("Coût d'entretien (TND)", compute='_compute_maintenance', digits=(10, 3))
    state = fields.Selection([
        ('available', 'Disponible'),
        ('on_ride', 'En course'),
        ('maintenance', 'Maintenance'),
    ], default='available', string='Statut', required=True, tracking=True)
    active = fields.Boolean(default=True)
    ride_ids = fields.One2many('vtc.ride', 'vehicle_id', 'Courses')
    ride_count = fields.Integer('Nb courses', compute='_compute_ride_count')
    display_label = fields.Char('Véhicule', compute='_compute_display_label', store=True)

    _sql_constraints = [
        ('plate_unique', 'unique(plate)', "L'immatriculation doit être unique."),
    ]

    @api.depends('brand', 'model', 'plate')
    def _compute_display_label(self):
        for v in self:
            v.display_label = f"{v.brand or ''} {v.model or ''} [{v.plate or ''}]".strip()

    def _compute_ride_count(self):
        for v in self:
            v.ride_count = len(v.ride_ids)

    @api.depends('insurance_expiry', 'inspection_expiry')
    def _compute_documents_valid(self):
        today = fields.Date.context_today(self)
        for v in self:
            dates = [d for d in (v.insurance_expiry, v.inspection_expiry) if d]
            v.documents_valid = all(d >= today for d in dates)
            v.document_status = document_status(dates, today)

    @api.depends('maintenance_ids.state', 'maintenance_ids.cost', 'maintenance_ids.odometer')
    def _compute_maintenance(self):
        for v in self:
            done = v.maintenance_ids.filtered(lambda m: m.state == 'done')
            v.maintenance_count = len(v.maintenance_ids)
            v.maintenance_cost = sum(done.mapped('cost'))
            v.odometer = max(v.maintenance_ids.mapped('odometer'), default=0)

    @api.constrains('year')
    def _check_year(self):
        max_year = fields.Date.context_today(self).year + 1
        for v in self:
            if v.year and not 1990 <= v.year <= max_year:
                raise ValidationError(_("L'année du véhicule doit être comprise entre 1990 et %s.", max_year))

    @api.model
    def _normalize_plate(self, vals):
        if vals.get('plate'):
            vals['plate'] = ' '.join(vals['plate'].upper().split())
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        return super().create([self._normalize_plate(vals) for vals in vals_list])

    def write(self, vals):
        return super().write(self._normalize_plate(vals))

    # --- Actions ---
    def action_set_maintenance(self):
        if self.filtered(lambda v: v.state == 'on_ride'):
            raise UserError(_('Un véhicule en course ne peut pas passer en maintenance.'))
        self.write({'state': 'maintenance'})

    def action_set_available(self):
        self.write({'state': 'available'})

    def action_view_rides(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('vtc_management.action_vtc_ride')
        action.update({
            'domain': [('vehicle_id', '=', self.id)],
            'view_mode': 'list,form',
            'views': [(False, 'list'), (False, 'form')],
            'context': {},
        })
        return action

    def action_view_maintenance(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('vtc_management.action_vtc_maintenance')
        action.update({
            'domain': [('vehicle_id', '=', self.id)],
            'view_mode': 'list,form',
            'views': [(False, 'list'), (False, 'form')],
            'context': {'default_vehicle_id': self.id},
        })
        return action

    # --- Tâche planifiée ---
    @api.model
    def _cron_document_alerts(self):
        """Crée une activité « à faire » pour chaque document expiré ou bientôt expiré."""
        limit = fields.Date.context_today(self) + timedelta(days=EXPIRY_WARNING_DAYS)
        managers = self.env.ref('vtc_management.group_vtc_manager').users
        user = managers.filtered(lambda u: u.active and u.id != SUPERUSER_ID)[:1] or self.env.user
        documents = [
            ('vtc.vehicle', 'insurance_expiry', _("Renouveler l'assurance")),
            ('vtc.vehicle', 'inspection_expiry', _('Passer la visite technique')),
            ('vtc.driver', 'license_expiry', _('Renouveler le permis de conduire')),
        ]
        for model, field, summary in documents:
            for record in self.env[model].search([(field, '!=', False), (field, '<=', limit)]):
                if not record.activity_ids.filtered(lambda a: a.summary == summary):
                    record.activity_schedule('mail.mail_activity_data_todo', date_deadline=record[field],
                                             summary=summary, user_id=user.id)
