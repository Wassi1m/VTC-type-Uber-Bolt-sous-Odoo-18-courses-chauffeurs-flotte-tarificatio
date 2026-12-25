from odoo import _, fields, models


class VtcCategory(models.Model):
    """Catégorie de service (Eco, Confort, Van...) et sa grille tarifaire."""
    _name = 'vtc.category'
    _description = 'Catégorie de service'
    _order = 'sequence, id'

    name = fields.Char('Nom', required=True)
    sequence = fields.Integer(default=10)
    color = fields.Integer('Couleur')
    description = fields.Char('Description')
    base_fare = fields.Float('Prise en charge (TND)', default=1.0, digits=(10, 3))
    price_per_km = fields.Float('Prix / km (TND)', default=0.8, digits=(10, 3))
    price_per_min = fields.Float('Prix / minute (TND)', default=0.1, digits=(10, 3))
    min_fare = fields.Float('Tarif minimum (TND)', default=3.0, digits=(10, 3))
    night_surcharge = fields.Float(
        'Majoration de nuit (%)', default=50.0,
        help="Appliquée aux courses demandées entre 21h00 et 05h00 (heure de Tunis).")
    seats = fields.Integer('Places', default=4)
    active = fields.Boolean(default=True)
    vehicle_ids = fields.One2many('vtc.vehicle', 'category_id', 'Véhicules')
    ride_ids = fields.One2many('vtc.ride', 'category_id', 'Courses')

    # --- Indicateurs du tableau de bord ---
    vehicle_count = fields.Integer('Nb véhicules', compute='_compute_dashboard')
    available_vehicle_count = fields.Integer('Véhicules disponibles', compute='_compute_dashboard')
    pending_ride_count = fields.Integer('Courses en attente', compute='_compute_dashboard')
    active_ride_count = fields.Integer('Courses en cours', compute='_compute_dashboard')
    done_ride_count = fields.Integer('Courses terminées', compute='_compute_dashboard')
    revenue_total = fields.Float("Chiffre d'affaires", compute='_compute_dashboard', digits=(10, 3))
    commission_total = fields.Float('Commissions', compute='_compute_dashboard', digits=(10, 3))

    _sql_constraints = [
        ('prices_positive',
         'CHECK(base_fare >= 0 AND price_per_km >= 0 AND price_per_min >= 0 '
         'AND min_fare >= 0 AND night_surcharge >= 0)',
         'Les tarifs doivent être positifs.'),
        ('seats_positive', 'CHECK(seats > 0)', 'Le nombre de places doit être strictement positif.'),
    ]

    def compute_fare(self, distance_km, duration_min, night=False):
        """Calcule le prix d'une course pour cette catégorie.

        prix = max(prise en charge + distance x prix/km + durée x prix/min, tarif minimum)
        puis majoration de nuit éventuelle. Arrondi au millime (3 décimales).
        """
        self.ensure_one()
        price = self.base_fare + distance_km * self.price_per_km + duration_min * self.price_per_min
        price = max(price, self.min_fare)
        if night:
            price *= 1 + self.night_surcharge / 100.0
        return round(price, 3)

    def _compute_dashboard(self):
        domain = [('category_id', 'in', self.ids)]
        rides = {}
        for category, state, count, price, commission in self.env['vtc.ride']._read_group(
                domain, ['category_id', 'state'], ['__count', 'price:sum', 'commission_amount:sum']):
            rides[(category.id, state)] = (count, price, commission)
        vehicles = {}
        for category, state, count in self.env['vtc.vehicle']._read_group(
                domain, ['category_id', 'state'], ['__count']):
            vehicles[(category.id, state)] = count

        for cat in self:
            def nb(state):
                return rides.get((cat.id, state), (0, 0.0, 0.0))[0]
            done = rides.get((cat.id, 'done'), (0, 0.0, 0.0))
            cat.pending_ride_count = nb('requested')
            cat.active_ride_count = nb('accepted') + nb('in_progress')
            cat.done_ride_count = done[0]
            cat.revenue_total = done[1]
            cat.commission_total = done[2]
            cat.available_vehicle_count = vehicles.get((cat.id, 'available'), 0)
            cat.vehicle_count = sum(c for (cid, _s), c in vehicles.items() if cid == cat.id)

    # --- Actions du tableau de bord ---
    def _open_rides(self, name, domain):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('vtc_management.action_vtc_ride')
        action.update({
            'name': name,
            'domain': [('category_id', '=', self.id)] + domain,
            'context': {'default_category_id': self.id},
            'view_mode': 'list,kanban,form',
            'views': [(False, 'list'), (False, 'kanban'), (False, 'form')],
        })
        return action

    def action_new_ride(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Nouvelle course'),
            'res_model': 'vtc.ride',
            'view_mode': 'form',
            'views': [(False, 'form')],
            'target': 'current',
            'context': {'default_category_id': self.id},
        }

    def action_view_pending(self):
        return self._open_rides(_('Courses en attente — %s', self.name), [('state', '=', 'requested')])

    def action_view_active(self):
        return self._open_rides(_('Courses en cours — %s', self.name),
                                [('state', 'in', ('accepted', 'in_progress'))])

    def action_view_done(self):
        return self._open_rides(_('Courses terminées — %s', self.name), [('state', '=', 'done')])

    def action_view_vehicles(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('vtc_management.action_vtc_vehicle')
        action['domain'] = [('category_id', '=', self.id)]
        action['context'] = {'default_category_id': self.id}
        return action
