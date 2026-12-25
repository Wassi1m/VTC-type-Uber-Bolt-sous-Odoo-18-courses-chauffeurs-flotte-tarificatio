from datetime import date, datetime, timedelta

from dateutil.relativedelta import relativedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, new_test_user, tagged

from .test_vtc import DAY, NIGHT, VtcCommon


@tagged('post_install', '-at_install', 'vtc')
class TestVtcFeatures(VtcCommon):
    """Réservations, remises, portefeuille, entretien, réclamations et versements."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.now = fields.Datetime.now()

    def _done_ride(self, **kw):
        ride = self._ride(driver_id=self.driver_a.id, vehicle_id=self.vehicle_a.id, **kw)
        ride.action_accept()
        ride.action_start()
        ride.action_finish()
        return ride

    def _recharge(self, amount):
        self.env['vtc.wallet.recharge'].create({'client_id': self.client.id, 'amount': amount}).action_confirm()

    # ---------------- Réservations ----------------
    def test_50_booking_uses_departure_time(self):
        """La majoration de nuit dépend de l'heure de départ, pas de l'heure d'appel."""
        ride = self._ride(booking_type='scheduled', scheduled_date=NIGHT, request_date=DAY)
        self.assertEqual(ride.planned_date, NIGHT)
        self.assertTrue(ride.is_night)
        self.assertAlmostEqual(ride.price, 15.0)

    def test_51_booking_requires_date(self):
        with self.assertRaises(ValidationError):
            self._ride(booking_type='scheduled')

    def test_52_booking_cannot_block_driver_too_early(self):
        ride = self._ride(booking_type='scheduled', scheduled_date=self.now + timedelta(hours=5))
        self.assertFalse(ride.can_dispatch)
        with self.assertRaises(UserError):
            ride.action_auto_assign()
        self.assertEqual(self.driver_a.state, 'online')

    def test_53_cron_assigns_only_close_bookings(self):
        close = self._ride(booking_type='scheduled', scheduled_date=self.now + timedelta(minutes=20))
        far = self._ride(booking_type='scheduled', scheduled_date=self.now + timedelta(hours=5))
        old = self._ride(booking_type='scheduled', scheduled_date=self.now - timedelta(days=2))
        self.env['vtc.ride']._cron_dispatch_scheduled()
        self.assertEqual(close.state, 'accepted')
        self.assertEqual(far.state, 'requested')
        self.assertEqual(old.state, 'requested')

    def test_54_cron_keeps_preselected_driver(self):
        ride = self._ride(booking_type='scheduled', scheduled_date=self.now + timedelta(minutes=20),
                          zone_id=self.zone_lac.id, driver_id=self.driver_b.id, vehicle_id=self.vehicle_b.id)
        self.env['vtc.ride']._cron_dispatch_scheduled()
        self.assertEqual(ride.driver_id, self.driver_b)
        self.assertEqual(ride.state, 'accepted')

    def test_55_cron_survives_without_driver(self):
        (self.driver_a | self.driver_b).action_go_offline()
        ride = self._ride(booking_type='scheduled', scheduled_date=self.now + timedelta(minutes=20))
        self.env['vtc.ride']._cron_dispatch_scheduled()
        self.assertEqual(ride.state, 'requested')

    def test_56_calendar_drag_moves_departure(self):
        ride = self._ride(booking_type='scheduled', scheduled_date=self.now + timedelta(hours=5))
        target = self.now + timedelta(days=1)
        ride.write({'scheduled_date': target, 'planned_end_date': target + timedelta(minutes=20)})
        self.assertEqual(ride.planned_date, target)

    # ---------------- Formulaire ----------------
    def test_60_zones_fill_distance(self):
        self.zone_lac.write({'latitude': 36.838, 'longitude': 10.24})
        self.zone_marsa.write({'latitude': 36.878, 'longitude': 10.324})
        self.client.write({'favorite_address': 'Lac 2', 'favorite_zone_id': self.zone_lac.id})
        form = Form(self.env['vtc.ride'])
        form.client_id = self.client
        self.assertEqual(form.pickup, 'Lac 2')
        form.category_id = self.eco
        form.destination = 'La Marsa'
        form.dropoff_zone_id = self.zone_marsa
        self.assertTrue(10 < form.distance_km < 15, form.distance_km)
        self.assertGreater(form.duration_min, 0)
        self.assertGreater(form.save().price, self.eco.min_fare)

    def test_61_estimate_matches_ride_price(self):
        wizard = self.env['vtc.fare.estimate'].create({
            'distance_km': 10, 'duration_min': 20, 'date': NIGHT, 'category_id': self.eco.id})
        line = wizard.line_ids.filtered(lambda l: l.category_id == self.eco)
        self.assertAlmostEqual(line.price, 15.0)
        context = wizard.action_create_ride()['context']
        self.assertEqual(context['default_category_id'], self.eco.id)

    # ---------------- Remises ----------------
    def _promo(self, **kw):
        vals = {'name': 'Test', 'code': 'test 20', 'discount_type': 'percent', 'value': 20.0}
        vals.update(kw)
        return self.env['vtc.promo'].create(vals)

    def test_70_promo_discount(self):
        promo = self._promo()
        self.assertEqual(promo.code, 'TEST20')
        ride = self._ride(promo_id=promo.id)
        self.assertAlmostEqual(ride.gross_price, 10.0)
        self.assertAlmostEqual(ride.discount_amount, 2.0)
        self.assertAlmostEqual(ride.price, 8.0)

    def test_71_promo_limits(self):
        self.assertAlmostEqual(self._ride(promo_id=self._promo(max_discount=1.5).id).price, 8.5)
        fixed = self._promo(code='FIXE', discount_type='fixed', value=50.0, limit_per_client=0)
        self.assertAlmostEqual(self._ride(promo_id=fixed.id).price, 0.0, msg='Jamais de prix négatif')
        minimum = self._promo(code='MINI', min_price=30.0)
        self.assertAlmostEqual(self._ride(promo_id=minimum.id).price, 10.0)

    def test_72_promo_rejected(self):
        yesterday = date.today() - timedelta(days=1)
        expired = self._promo(code='VIEUX', date_start=yesterday - timedelta(days=5), date_end=yesterday)
        with self.assertRaises(ValidationError):
            self._ride(promo_id=expired.id)
        once = self._promo(code='UNEFOIS')
        first = self._ride(promo_id=once.id)
        with self.assertRaises(ValidationError):
            self._ride(promo_id=once.id)
        first.action_cancel()
        self.assertTrue(self._ride(promo_id=once.id), "Une course annulée libère l'utilisation du code")

    def test_73_loyalty_best_discount_only(self):
        self._done_ride(distance_km=200)            # plus de 100 TND : niveau Argent
        self.assertEqual(self.client.loyalty_level, 'silver')
        self.assertAlmostEqual(self._ride().price, 9.5)
        self.assertAlmostEqual(self._ride(promo_id=self._promo().id).price, 8.0, msg='Remises non cumulées')

    # ---------------- Portefeuille ----------------
    def test_80_wallet_payment(self):
        self._recharge(25.0)
        self._done_ride(payment_method='wallet')
        self.assertAlmostEqual(self.client.wallet_balance, 15.0)

    def test_81_wallet_insufficient(self):
        self._recharge(5.0)
        ride = self._ride(driver_id=self.driver_a.id, vehicle_id=self.vehicle_a.id, payment_method='wallet')
        with self.assertRaises(UserError):
            ride.action_accept()

    # ---------------- Annulation et verrouillage ----------------
    def test_85_cancel_wizard(self):
        ride = self._ride()
        self.env['vtc.cancel.wizard'].create({'ride_id': ride.id, 'cancel_category': 'no_show'}).action_confirm()
        self.assertEqual((ride.state, ride.cancel_category), ('cancelled', 'no_show'))

    def test_86_done_ride_is_locked(self):
        ride = self._done_ride()
        with self.assertRaises(UserError):
            ride.payment_method = 'card'
        ride.write({'rating': '5', 'feedback': 'Parfait'})
        self.assertAlmostEqual(self.driver_a.rating, 5.0)

    def test_87_zero_star_means_not_rated(self):
        self._done_ride().rating = '0'
        self._done_ride().rating = '4'
        self.assertAlmostEqual(self.driver_a.rating, 4.0)

    # ---------------- Entretien ----------------
    def test_90_maintenance_blocks_vehicle(self):
        job = self.env['vtc.maintenance'].create({'vehicle_id': self.vehicle_a.id, 'maintenance_type': 'oil'})
        job.action_start()
        self.assertEqual(self.vehicle_a.state, 'maintenance')
        ride = self._ride(zone_id=self.zone_lac.id)
        ride.action_auto_assign()
        self.assertEqual(ride.driver_id, self.driver_b)
        job.cost = 80.0
        job.action_done()
        self.assertEqual(self.vehicle_a.state, 'available')
        self.assertAlmostEqual(self.vehicle_a.maintenance_cost, 80.0)

    def test_91_inspection_renews_document(self):
        self.vehicle_a.inspection_expiry = date.today() - timedelta(days=1)
        job = self.env['vtc.maintenance'].create({'vehicle_id': self.vehicle_a.id, 'maintenance_type': 'inspection'})
        with self.assertRaises(UserError):
            job.action_done()
        job.new_expiry = date.today() + relativedelta(years=1)
        job.action_done()
        self.assertEqual(self.vehicle_a.document_status, 'ok')

    def test_92_document_alerts_not_duplicated(self):
        self.vehicle_a.insurance_expiry = date.today() + timedelta(days=10)
        self.assertEqual(self.vehicle_a.document_status, 'soon')
        self.env['vtc.vehicle']._cron_document_alerts()
        self.env['vtc.vehicle']._cron_document_alerts()
        self.assertEqual(len(self.vehicle_a.activity_ids), 1)

    # ---------------- Réclamations ----------------
    def test_95_complaint_refund(self):
        complaint = self.env['vtc.complaint'].create({
            'client_id': self.client.id, 'ride_id': self._done_ride().id, 'description': 'Retard'})
        self.assertEqual(complaint.driver_id, self.driver_a)
        complaint.action_start()
        with self.assertRaises(UserError):
            complaint.action_resolve()
        complaint.write({'resolution': 'Excuses', 'refund_amount': 5.0})
        complaint.action_resolve()
        self.assertAlmostEqual(self.client.wallet_balance, 5.0)
        with self.assertRaises(UserError):
            complaint.action_resolve()              # pas de double remboursement
        self.assertAlmostEqual(self.client.wallet_balance, 5.0)

    # ---------------- Versements ----------------
    def test_100_payout_nets_cash_and_card(self):
        """Carte : +8 TND de part chauffeur. Espèces : -2 TND de commission. Solde : 6 TND."""
        rides = self._done_ride(payment_method='card') | self._done_ride(payment_method='cash')
        self.assertAlmostEqual(self.driver_a.balance_due, 6.0)
        self.env['vtc.payout.generate'].create({
            'date_from': DAY.date(), 'date_to': DAY.date(), 'driver_ids': [(6, 0, self.driver_a.ids)],
        }).action_generate()
        payout = rides.payout_id
        self.assertEqual(len(payout), 1)
        self.assertAlmostEqual(payout.net_amount, 6.0)
        self.assertEqual(payout.direction, 'to_driver')
        payout.action_pay()
        self.assertAlmostEqual(self.driver_a.balance_due, 0.0)
        with self.assertRaises(UserError):
            payout.date_to = date.today()
        with self.assertRaises(UserError):
            payout.unlink()

    def test_101_ride_settled_once(self):
        self._done_ride()
        vals = {'driver_id': self.driver_a.id, 'date_from': DAY.date(), 'date_to': DAY.date()}
        first, second = self.env['vtc.payout'].create(vals), self.env['vtc.payout'].create(vals)
        self.assertEqual((first.ride_count, second.ride_count), (1, 0))
        self.assertEqual(first.direction, 'from_driver')

    def test_102_payout_period_uses_local_day(self):
        """23h30 UTC le 15 = 0h30 le 16 à Tunis : la course appartient au 16."""
        self._done_ride(request_date=datetime(2026, 1, 15, 23, 30))
        vals = {'driver_id': self.driver_a.id, 'date_from': date(2026, 1, 15), 'date_to': date(2026, 1, 15)}
        self.assertEqual(self.env['vtc.payout'].create(vals).ride_count, 0)
        vals.update(date_from=date(2026, 1, 16), date_to=date(2026, 1, 16))
        self.assertEqual(self.env['vtc.payout'].create(vals).ride_count, 1)

    # ---------------- Tableau de bord et droits ----------------
    def test_110_dashboard_data(self):
        Dashboard = self.env['vtc.dashboard']
        before = {k['key']: k['value'] for k in Dashboard.get_data('today')['kpis']}
        self._done_ride(request_date=self.now, booking_type='now', distance_km=100.0)
        self._ride(request_date=self.now - timedelta(minutes=15))
        for period, points in (('today', 1), ('week', 7), ('month', 30), ('year', 12)):
            data = Dashboard.get_data(period)
            self.assertEqual(len(data['revenue']), points)
            self.assertEqual(len(data['hours']), 24)
        data = Dashboard.get_data('today')
        kpis = {k['key']: k['value'] for k in data['kpis']}
        price = self.env['vtc.ride'].search([('client_id', '=', self.client.id), ('state', '=', 'done')]).price
        self.assertEqual(kpis['done'], before['done'] + 1)
        self.assertAlmostEqual(kpis['revenue'], before['revenue'] + price)
        self.assertAlmostEqual(data['revenue'][-1]['value'], kpis['revenue'], places=2)
        self.assertTrue(any(alert['level'] == 'danger' for alert in data['alerts']))

    def test_111_operator_rights(self):
        operator = new_test_user(self.env, 'vtc_op', groups='vtc_management.group_vtc_operator')
        data = self.env['vtc.dashboard'].with_user(operator).get_data('week')
        self.assertNotIn('commission', [k['key'] for k in data['kpis']])
        with self.assertRaises(AccessError):
            self.env['vtc.payout'].with_user(operator).search([])
        # Un opérateur mène une course de bout en bout, portefeuille compris.
        self.env['vtc.wallet.recharge'].with_user(operator).create(
            {'client_id': self.client.id, 'amount': 30}).action_confirm()
        ride = self._ride(payment_method='wallet').with_user(operator)
        ride.action_auto_assign()
        ride.action_start()
        ride.action_finish()
        self.assertEqual(ride.state, 'done')
        self.assertAlmostEqual(self.client.wallet_balance, 20.0)
