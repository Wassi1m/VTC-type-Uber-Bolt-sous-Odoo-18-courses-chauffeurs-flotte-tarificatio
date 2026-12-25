from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class VtcPromo(models.Model):
    """Code promotionnel utilisable sur une course."""
    _name = 'vtc.promo'
    _description = 'Code promo'
    _rec_names_search = ['code', 'name']
    _order = 'date_end desc, id desc'

    name = fields.Char('Nom de la promotion', required=True)
    code = fields.Char('Code', required=True, help='Code communiqué au client, ex. : BIENVENUE')
    discount_type = fields.Selection([
        ('percent', 'Pourcentage'), ('fixed', 'Montant fixe'),
    ], 'Type de remise', default='percent', required=True)
    value = fields.Float('Valeur', required=True, default=10.0, digits=(10, 3),
                         help='En % ou en TND selon le type de remise.')
    max_discount = fields.Float('Remise maximale (TND)', digits=(10, 3), help='0 = pas de plafond')
    min_price = fields.Float('Prix minimum de la course (TND)', digits=(10, 3))
    date_start = fields.Date('Valable du', default=fields.Date.context_today, required=True)
    date_end = fields.Date("Jusqu'au", help='Vide = sans date de fin')
    usage_limit = fields.Integer("Nombre total d'utilisations", help='0 = illimité')
    limit_per_client = fields.Integer('Utilisations par client', default=1, help='0 = illimité')
    category_ids = fields.Many2many('vtc.category', string='Catégories concernées',
                                    help='Vide = toutes les catégories')
    active = fields.Boolean('Actif', default=True)
    ride_ids = fields.One2many('vtc.ride', 'promo_id', 'Courses')
    usage_count = fields.Integer('Utilisations', compute='_compute_usage')
    discount_total = fields.Float('Remises accordées (TND)', compute='_compute_usage', digits=(10, 3))
    status = fields.Selection([
        ('upcoming', 'À venir'), ('valid', 'Valable'), ('expired', 'Expiré'), ('exhausted', 'Épuisé'),
    ], 'Statut', compute='_compute_status')

    _sql_constraints = [
        ('code_unique', 'unique(code)', 'Ce code promo existe déjà.'),
        ('value_positive', 'CHECK(value > 0)', 'La valeur de la remise doit être strictement positive.'),
        ('percent_max', "CHECK(discount_type != 'percent' OR value <= 100)",
         'Une remise en pourcentage ne peut pas dépasser 100 %.'),
    ]

    @api.constrains('date_start', 'date_end')
    def _check_dates(self):
        for p in self:
            if p.date_end and p.date_end < p.date_start:
                raise ValidationError(_('La date de fin doit être postérieure à la date de début.'))

    @api.depends('code', 'discount_type', 'value')
    def _compute_display_name(self):
        for p in self:
            unit = '%' if p.discount_type == 'percent' else 'TND'
            p.display_name = f"{p.code or ''} (-{p.value:g} {unit})"

    def _compute_usage(self):
        data = {promo.id: (count, total) for promo, count, total in self.env['vtc.ride']._read_group(
            [('promo_id', 'in', self.ids), ('state', '!=', 'cancelled')],
            ['promo_id'], ['__count', 'discount_amount:sum'])}
        for p in self:
            p.usage_count, p.discount_total = data.get(p.id, (0, 0.0))

    @api.depends('date_start', 'date_end', 'usage_limit')
    def _compute_status(self):
        today = fields.Date.context_today(self)
        for p in self:
            if p.date_start and p.date_start > today:
                p.status = 'upcoming'
            elif p.date_end and p.date_end < today:
                p.status = 'expired'
            elif p.usage_limit and p.usage_count >= p.usage_limit:
                p.status = 'exhausted'
            else:
                p.status = 'valid'

    @api.model
    def _normalize_code(self, vals):
        if vals.get('code'):
            vals['code'] = ''.join(vals['code'].upper().split())
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        return super().create([self._normalize_code(vals) for vals in vals_list])

    def write(self, vals):
        return super().write(self._normalize_code(vals))

    def _check_usable(self, ride):
        """Lève une erreur claire si ce code ne peut pas être utilisé pour cette course."""
        self.ensure_one()
        today = fields.Date.context_today(self)
        if not self.active or self.date_start > today or (self.date_end and self.date_end < today):
            raise ValidationError(_("Le code promo %s n'est pas valable aujourd'hui.", self.code))
        if self.category_ids and ride.category_id not in self.category_ids:
            raise ValidationError(_('Le code promo %(code)s ne concerne pas la catégorie %(cat)s.',
                                    code=self.code, cat=ride.category_id.name))
        others = [('promo_id', '=', self.id), ('state', '!=', 'cancelled'), ('id', '!=', ride.id)]
        Ride = self.env['vtc.ride']
        if self.usage_limit and Ride.search_count(others) >= self.usage_limit:
            raise ValidationError(_("Le code promo %s a atteint son nombre maximum d'utilisations.", self.code))
        if self.limit_per_client and Ride.search_count(
                others + [('client_id', '=', ride.client_id.id)]) >= self.limit_per_client:
            raise ValidationError(_('%(client)s a déjà utilisé le code promo %(code)s.',
                                    client=ride.client_id.name, code=self.code))

    def _get_discount(self, price):
        """Montant de la remise pour un prix donné, jamais supérieur au prix."""
        self.ensure_one()
        if price < self.min_price:
            return 0.0
        discount = price * self.value / 100.0 if self.discount_type == 'percent' else self.value
        if self.max_discount:
            discount = min(discount, self.max_discount)
        return round(min(discount, price), 3)

    def action_view_rides(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('vtc_management.action_vtc_ride')
        action.update({
            'domain': [('promo_id', '=', self.id)],
            'view_mode': 'list,form',
            'views': [(False, 'list'), (False, 'form')],
            'context': {},
        })
        return action
