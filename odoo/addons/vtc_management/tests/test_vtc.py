from datetime import date, datetime

from dateutil.relativedelta import relativedelta

from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged
from odoo.tools import mute_logger

DAY = datetime(2026, 1, 15, 11, 0)      # 12h00 à Tunis
NIGHT = datetime(2026, 1, 15, 22, 30)   # 23h30 à Tunis


class VtcCommon(TransactionCase):
    """Jeu de données partagé par les tests du module."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        future = date.today() + relativedelta(years=2)
        cls.zone_lac = cls.env['vtc.zone'].create({'name': 'Zone Test Lac'})
        cls.zone_marsa = cls.env['vtc.zone'].create({'name': 'Zone Test Marsa'})
        cls.eco = cls.env['vtc.category'].create({
            'name': 'Eco Test', 'base_fare': 1.0, 'price_per_km': 0.7,
            'price_per_min': 0.1, 'min_fare': 3.0, 'night_surcharge': 50.0, 'seats': 4,
        })
        cls.driver_a = cls.env['vtc.driver'].create({
            'name': 'Chauffeur A', 'license_expiry': future, 'zone_id': cls.zone_lac.id,
            'commission_rate': 20.0,
        })
        cls.driver_b = cls.env['vtc.driver'].create({
            'name': 'Chauffeur B', 'license_expiry': future, 'zone_id': cls.zone_marsa.id,
        })
        cls.vehicle_a = cls.env['vtc.vehicle'].create({
            'plate': '100 tu 1000', 'brand': 'Kia', 'model': 'Picanto',
            'category_id': cls.eco.id, 'driver_id': cls.driver_a.id,
        })
        cls.vehicle_b = cls.env['vtc.vehicle'].create({
            'plate': '101 TU 1001', 'brand': 'Hyundai', 'model': 'i10',
            'category_id': cls.eco.id, 'driver_id': cls.driver_b.id,
        })
        (cls.driver_a | cls.driver_b).action_go_online()
        cls.client = cls.env['vtc.client'].create({'name': 'Client Test', 'phone': '+216 55 123 456'})

    def _ride(self, **kw):
        vals = {
            'client_id': self.client.id, 'category_id': self.eco.id,
            'pickup': 'Lac 2', 'destination': 'La Marsa',
            'distance_km': 10.0, 'duration_min': 20.0, 'request_date': DAY,
        }
        vals.update(kw)
        return self.env['vtc.ride'].create(vals)


@tagged('post_install', '-at_install', 'vtc')
class TestVtc(VtcCommon):

    # ---------------- Tarification ----------------
    def test_01_price_day(self):
        """prix = 1 + 10 x 0,7 + 20 x 0,1 = 10 TND."""
        ride = self._ride()
        self.assertFalse(ride.is_night)
        self.assertAlmostEqual(ride.price, 10.0)
        self.assertTrue(ride.name.startswith('RIDE/'))

    def test_02_min_fare(self):
        """1 + 1 x 0,7 + 2 x 0,1 = 1,9 TND < tarif minimum 3 TND."""
        ride = self._ride(distance_km=1.0, duration_min=2.0)
        self.assertAlmostEqual(ride.price, 3.0)

    def test_03_night_surcharge(self):
        ride = self._ride(request_date=NIGHT)
        self.assertTrue(ride.is_night)
        self.assertAlmostEqual(ride.price, 15.0)

    def test_04_tariff_change_keeps_history(self):
        ride = self._ride()
        self.env.flush_all()        # la course est enregistrée avant le changement de tarif
        self.eco.price_per_km = 2.0
        self.assertAlmostEqual(ride.price, 10.0, msg="Le prix d'une course existante ne doit pas changer")

    # ---------------- Cycle de vie ----------------
    def test_10_full_workflow(self):
        ride = self._ride(driver_id=self.driver_a.id, vehicle_id=self.vehicle_a.id,
                          dropoff_zone_id=self.zone_marsa.id)
        ride.action_accept()
        self.assertEqual(ride.state, 'accepted')
        self.assertEqual(self.driver_a.state, 'busy')
        ride.action_start()
        self.assertEqual(self.vehicle_a.state, 'on_ride')
        ride.action_finish()
        self.assertEqual(ride.state, 'done')
        self.assertEqual(self.vehicle_a.state, 'available')
        self.assertEqual(self.driver_a.state, 'online')
        self.assertEqual(self.driver_a.zone_id, self.zone_marsa, 'Le chauffeur se trouve à destination')
        self.assertAlmostEqual(ride.commission_amount, 2.0)
        self.assertAlmostEqual(ride.driver_amount, 8.0)
        self.assertEqual(self.driver_a.ride_count, 1)
        self.assertAlmostEqual(self.client.total_spent, 10.0)

    def test_11_cannot_skip_steps(self):
        ride = self._ride(driver_id=self.driver_a.id, vehicle_id=self.vehicle_a.id)
        with self.assertRaises(UserError):
            ride.action_finish()

    def test_12_cancel_releases_driver(self):
        ride = self._ride(driver_id=self.driver_a.id, vehicle_id=self.vehicle_a.id)
        ride.action_accept()
        ride.action_start()
        ride.action_cancel()
        self.assertEqual(ride.state, 'cancelled')
        self.assertEqual(self.driver_a.state, 'online')
        self.assertEqual(self.vehicle_a.state, 'available')

    def test_13_cannot_cancel_done(self):
        ride = self._ride(driver_id=self.driver_a.id, vehicle_id=self.vehicle_a.id)
        ride.action_accept()
        ride.action_start()
        ride.action_finish()
        with self.assertRaises(UserError):
            ride.action_cancel()

    # ---------------- Règles de gestion ----------------
    def test_20_expired_license_blocks(self):
        self.driver_a.license_expiry = date.today() - relativedelta(days=1)
        ride = self._ride(driver_id=self.driver_a.id, vehicle_id=self.vehicle_a.id)
        with self.assertRaises(UserError):
            ride.action_accept()

    def test_21_expired_documents_block(self):
        self.vehicle_a.inspection_expiry = date.today() - relativedelta(days=1)
        ride = self._ride(driver_id=self.driver_a.id, vehicle_id=self.vehicle_a.id)
        with self.assertRaises(UserError):
            ride.action_accept()

    def test_22_busy_driver_cannot_take_second_ride(self):
        self._ride(driver_id=self.driver_a.id, vehicle_id=self.vehicle_a.id).action_accept()
        ride2 = self._ride(driver_id=self.driver_a.id, vehicle_id=self.vehicle_a.id)
        with self.assertRaises(UserError):
            ride2.action_accept()

    @mute_logger('odoo.sql_db')
    def test_23_vehicle_must_belong_to_driver(self):
        with self.assertRaises(ValidationError):
            self._ride(driver_id=self.driver_a.id, vehicle_id=self.vehicle_b.id)

    def test_24_seats(self):
        with self.assertRaises(ValidationError):
            self._ride(passenger_count=5)

    def test_25_rating_only_when_done(self):
        with self.assertRaises(ValidationError):
            self._ride(rating='5')

    def test_26_go_online_requires_vehicle(self):
        driver = self.env['vtc.driver'].create({
            'name': 'Sans véhicule', 'license_expiry': date.today() + relativedelta(years=1)})
        with self.assertRaises(UserError):
            driver.action_go_online()

    def test_27_cin_format(self):
        with self.assertRaises(ValidationError):
            self.driver_a.cin = '12AB'

    def test_28_plate_normalized(self):
        self.assertEqual(self.vehicle_a.plate, '100 TU 1000')

    # ---------------- Affectation automatique ----------------
    def test_30_auto_assign_prefers_same_zone(self):
        ride = self._ride(zone_id=self.zone_marsa.id)
        ride.action_auto_assign()
        self.assertEqual(ride.driver_id, self.driver_b)
        self.assertEqual(ride.state, 'accepted')

    def test_31_auto_assign_skips_busy_driver(self):
        self._ride(zone_id=self.zone_marsa.id).action_auto_assign()   # B est occupé
        ride = self._ride(zone_id=self.zone_marsa.id)
        ride.action_auto_assign()
        self.assertEqual(ride.driver_id, self.driver_a)

    def test_32_auto_assign_no_driver(self):
        (self.driver_a | self.driver_b).action_go_offline()
        ride = self._ride()
        with self.assertRaises(UserError):
            ride.action_auto_assign()

    # ---------------- Tableau de bord ----------------
    def test_40_dashboard_counters(self):
        self._ride()
        done = self._ride(driver_id=self.driver_a.id, vehicle_id=self.vehicle_a.id)
        done.action_accept()
        done.action_start()
        done.action_finish()
        self.eco.invalidate_recordset()
        self.assertEqual(self.eco.pending_ride_count, 1)
        self.assertEqual(self.eco.done_ride_count, 1)
        self.assertAlmostEqual(self.eco.revenue_total, 10.0)
        self.assertEqual(self.eco.vehicle_count, 2)
