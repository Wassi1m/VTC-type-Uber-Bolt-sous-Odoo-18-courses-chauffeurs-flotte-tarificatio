"""Remplit la base avec une année d'activité FICTIVE (démonstration uniquement).

Utilisation, depuis la racine du projet :
    docker compose run --rm -T odoo odoo shell -d vtc --no-http < outils/donnees_fictives.py

Noms, téléphones et adresses e-mail sont inventés. Le script ne supprime rien et
refuse de s'exécuter deux fois sur la même base.
"""
import base64
import io
import random
from datetime import date, datetime, time, timedelta

from dateutil.relativedelta import relativedelta
from PIL import Image, ImageDraw, ImageFont

random.seed(2026)
env = env(context=dict(env.context, tracking_disable=True, mail_create_nolog=True, mail_notrack=True))  # noqa: F821
NOW = datetime.utcnow().replace(microsecond=0)
TODAY = date.today()
YEAR_START = TODAY.replace(day=1) - relativedelta(months=11)
MARKER = '+216 20 000 001'

FIRST_NAMES = ['Aymen', 'Salma', 'Nour', 'Bilel', 'Yasmine', 'Hatem', 'Olfa', 'Walid', 'Sarra', 'Anis', 'Mariem',
               'Tarek', 'Asma', 'Slim', 'Hela', 'Fares', 'Rim', 'Nizar', 'Dorra', 'Seif', 'Emna', 'Maher', 'Syrine',
               'Khaled', 'Wafa', 'Ramzi', 'Ghada', 'Zied', 'Leila', 'Houssem']
LAST_NAMES = ['Hammami', 'Jaziri', 'Bouslama', 'Ayari', 'Mejri', 'Karoui', 'Ben Youssef', 'Dridi', 'Sassi', 'Riahi',
              'Chebbi', 'Mabrouk', 'Guesmi', 'Oueslati', 'Belhadj', 'Nasri', 'Tlili', 'Khemiri', 'Zribi', 'Saidi']
PLACES = {
    'TUN': ['Avenue Habib Bourguiba', 'Place Barcelone', 'Rue de Marseille', 'Bab Bhar', 'Avenue de la Liberté'],
    'LAC': ['Rue du Lac Biwa', 'Les Berges du Lac 1', 'Les Berges du Lac 2', 'Tunisia Mall'],
    'MRS': ['La Marsa Plage', 'La Marsa Corniche', 'Marsa Ville', 'Sidi Bou Saïd'],
    'CAR': ['Carthage Byrsa', 'Carthage Hannibal', 'Carthage Présidence'],
    'ARI': ['Ariana Ville', 'Cité Ennasr 2', 'Technopole El Ghazala', "Avenue de l'Indépendance"],
    'MNZ': ['El Menzah 6', 'El Menzah 9', 'El Manar 2', 'Campus El Manar'],
    'BAR': ['Ben Arous Centre', 'Mégrine', 'Radès Port', 'Ezzahra'],
    'MAN': ['Campus de La Manouba', 'La Manouba Centre', 'Le Bardo'],
    'TUN-A': ['Aéroport Tunis-Carthage'],
}
FEEDBACKS = {
    5: ['Parfait, chauffeur très aimable.', 'Ponctuel et voiture impeccable.', 'Conduite très agréable.', False, False],
    4: ['Bonne course.', 'Un peu d\'attente mais rien de grave.', False, False],
    3: ['Correct, sans plus.', 'Itinéraire un peu long.', False],
    2: ['Retard important.', 'Véhicule peu propre.'],
}


def avatar(name):
    """Portrait neutre : initiales sur fond coloré."""
    color = random.choice(['#257de0', '#6a4ce2', '#008a17', '#b4531a', '#00796b', '#a83268', '#4a5568'])
    image = Image.new('RGB', (256, 256), color)
    initials = ''.join(part[0] for part in name.split()[:2]).upper()
    try:
        font = ImageFont.truetype('DejaVuSans-Bold.ttf', 100)
    except OSError:
        font = ImageFont.load_default(100)
    ImageDraw.Draw(image).text((128, 128), initials, fill='white', font=font, anchor='mm')
    output = io.BytesIO()
    image.save(output, 'PNG')
    return base64.b64encode(output.getvalue())


def unique_names(count, used):
    names = [f'{first} {last}' for first in FIRST_NAMES for last in LAST_NAMES]
    random.shuffle(names)
    return [name for name in names if name not in used][:count]


def main():
    if env['vtc.client'].with_context(active_test=False).search_count([('phone', '=', MARKER)]):
        print('RESULTAT : données fictives déjà présentes, rien à faire.')
        return
    zones = {z.code: z for z in env['vtc.zone'].search([]) if z.code in PLACES}
    cats = {key: env.ref(f'vtc_management.cat_{key}') for key in ('eco', 'comfort', 'van')}

    # ---------------- Chauffeurs et véhicules ----------------
    names = unique_names(60, set(env['vtc.driver'].search([]).mapped('name')))
    models = {
        'eco': [('Kia', 'Picanto'), ('Hyundai', 'i10'), ('Renault', 'Symbol'), ('Suzuki', 'Celerio'), ('Fiat', 'Tipo')],
        'comfort': [('Volkswagen', 'Jetta'), ('Toyota', 'Corolla'), ('Skoda', 'Octavia'), ('Peugeot', '508')],
        'van': [('Mercedes-Benz', 'Vito'), ('Volkswagen', 'Caravelle'), ('Hyundai', 'Staria')],
    }
    fleet = ['eco'] * 7 + ['comfort'] * 5 + ['van'] * 3
    new_drivers = env['vtc.driver']
    for index, key in enumerate(fleet):
        # Quelques documents expirent bientôt, pour alimenter les alertes.
        license_days = {2: 12, 9: 24, 14: -6}.get(index, random.randint(200, 1500))
        driver = env['vtc.driver'].create({
            'name': names[index], 'phone': f'+216 50 000 {index + 1:03d}',
            'email': f'chauffeur{index + 1}@example.com', 'cin': f'{90000001 + index}',
            'license_number': f'TN-{700100 + index}', 'license_expiry': TODAY + timedelta(days=license_days),
            'zone_id': random.choice(list(zones.values())).id, 'commission_rate': random.choice([18, 20, 20, 22]),
        })
        brand, model = random.choice(models[key])
        env['vtc.vehicle'].create({
            'plate': f'{221 + index} TU {1010 + index * 137}', 'brand': brand, 'model': model,
            'year': random.randint(2018, TODAY.year), 'color': random.choice(['Blanc', 'Noir', 'Gris', 'Bleu', 'Rouge']),
            'category_id': cats[key].id, 'driver_id': driver.id,
            'insurance_expiry': TODAY + timedelta(days={4: 9, 11: 20}.get(index, random.randint(60, 340))),
            'inspection_expiry': TODAY + timedelta(days={7: 15}.get(index, random.randint(60, 340))),
        })
        new_drivers |= driver
    new_drivers[:11].action_go_online()
    new_drivers[13].action_suspend()

    # ---------------- Clients ----------------
    client_names = unique_names(45, set(names[:15]) | set(env['vtc.client'].search([]).mapped('name')))
    clients = env['vtc.client']
    for index, name in enumerate(client_names):
        code = random.choice(list(zones))
        clients |= env['vtc.client'].create({
            'name': name, 'phone': f'+216 20 000 {index + 1:03d}',
            'email': f'client{index + 1}@example.com' if index % 3 else False,
            'favorite_zone_id': zones[code].id, 'favorite_address': random.choice(PLACES[code]),
        })
    for person in list(env['vtc.driver'].search([])) + list(env['vtc.client'].search([])):
        if not person.image:
            person.image = avatar(person.name)

    # ---------------- Codes promo (dates définitives posées à la fin) ----------------
    promos = env['vtc.promo'].create([
        {'name': "Offre d'été", 'code': 'ETE15', 'value': 15, 'limit_per_client': 0, 'date_start': YEAR_START},
        {'name': 'Week-end malin', 'code': 'WEEKEND10', 'value': 10, 'limit_per_client': 0, 'date_start': YEAR_START},
        {'name': 'Tarif étudiant', 'code': 'ETUDIANT', 'discount_type': 'fixed', 'value': 2, 'min_price': 8,
         'limit_per_client': 0, 'date_start': YEAR_START, 'category_ids': [(6, 0, cats['eco'].ids)]},
    ])
    summer, weekend, student = promos

    # ---------------- Courses passées ----------------
    vehicles = env['vtc.vehicle'].search([('driver_id', '!=', False), ('state', '!=', 'maintenance')])
    # Chaque chauffeur et chaque client a son propre niveau d'activité et de qualité.
    activity = {v.id: random.uniform(0.5, 1.6) * {'eco': 1.5, 'comfort': 1.0, 'van': 0.5}[
        next(k for k, c in cats.items() if c == v.category_id)] for v in vehicles}
    quality = {v.id: random.choice([[5, 5, 5, 4], [5, 5, 4, 4], [5, 4, 4, 3], [4, 4, 3, 2]]) for v in vehicles}
    regulars = list(clients)
    client_weights = [random.uniform(0.3, 1) if i % 6 else 3.5 for i in range(len(regulars))]
    hour_weights = [2, 1, 1, 1, 1, 2, 5, 9, 11, 8, 6, 5, 6, 6, 5, 5, 7, 10, 11, 8, 6, 5, 4, 3]

    def trip(code_from=None):
        origin = code_from or random.choices(list(zones), [9, 8, 6, 3, 7, 6, 4, 3, 7])[0]
        target = random.choices(list(zones), [9, 8, 6, 3, 7, 6, 4, 3, 8])[0]
        if target == origin and len(PLACES[origin]) == 1:
            target = 'TUN'
        distance, _duration = zones[origin]._estimate_trip(zones[target])
        distance = round(distance * random.uniform(0.9, 1.15), 1)
        start, end = random.choice(PLACES[origin]), random.choice(PLACES[target])
        while end == start:
            end = random.choice(PLACES[target])
        return {
            'pickup': start, 'destination': end,
            'zone_id': zones[origin].id, 'dropoff_zone_id': zones[target].id,
            'distance_km': distance, 'duration_min': round(distance * random.uniform(1.7, 2.4) + 3),
        }

    past, day = [], YEAR_START
    total_days = (TODAY - YEAR_START).days or 1
    while day <= TODAY:
        # L'activité augmente au fil de l'année, avec un pic le vendredi et le samedi.
        mean = 1 + 4.5 * (day - YEAR_START).days / total_days
        for _i in range(round(mean * random.uniform(0.6, 1.4) * (1.35 if day.weekday() in (4, 5) else 1))):
            hour = random.choices(range(24), hour_weights)[0]
            when = datetime.combine(day, time(hour, random.randint(0, 59))) - timedelta(hours=1)  # Tunis = UTC+1
            if when > NOW - timedelta(hours=1):
                continue
            vehicle = random.choices(vehicles, [activity[v.id] for v in vehicles])[0]
            vals = dict(trip(), client_id=random.choices(regulars, client_weights)[0].id,
                        category_id=vehicle.category_id.id, request_date=when,
                        passenger_count=random.randint(1, min(vehicle.seats, 3 if vehicle.seats < 5 else 6)),
                        payment_method=random.choices(['cash', 'card', 'wallet'], [55, 33, 12])[0])
            if random.random() < 0.08:
                vals.update(state='cancelled', cancel_category=random.choices(
                    ['no_show', 'client', 'wait', 'no_driver', 'driver', 'mistake'], [4, 5, 4, 2, 1, 1])[0])
            else:
                start = when + timedelta(minutes=random.randint(4, 14))
                vals.update(state='done', driver_id=vehicle.driver_id.id, vehicle_id=vehicle.id, start_date=start,
                            end_date=start + timedelta(minutes=vals['duration_min']))
                if random.random() < 0.75:
                    rating = random.choice(quality[vehicle.id])
                    vals.update(rating=str(rating), feedback=random.choice(FEEDBACKS[rating]))
                if day.month in (7, 8) and random.random() < 0.3:
                    vals['promo_id'] = summer.id
                elif day.weekday() >= 5 and random.random() < 0.15:
                    vals['promo_id'] = weekend.id
                elif vehicle.category_id == cats['eco'] and random.random() < 0.08:
                    vals['promo_id'] = student.id
            past.append(vals)
        day += timedelta(days=1)
    past.sort(key=lambda vals: vals['request_date'])
    rides = env['vtc.ride']
    for index in range(0, len(past), 200):
        rides |= env['vtc.ride'].create(past[index:index + 200])
    env.flush_all()
    if TODAY > date(TODAY.year, 8, 31):
        summer.write({'date_start': date(TODAY.year, 7, 1), 'date_end': date(TODAY.year, 8, 31)})

    # ---------------- Portefeuilles ----------------
    done = rides.filtered(lambda r: r.state == 'done')
    moves = []
    for client in clients:
        paid = done.filtered(lambda r: r.client_id == client and r.payment_method == 'wallet' and r.price)
        balance = 0.0
        for ride in paid.sorted('request_date'):
            if balance < ride.price:
                amount = max(random.choice([20, 30, 50]), 10 * (int(ride.price // 10) + 1))
                balance += amount
                moves.append({'client_id': client.id, 'move_type': 'recharge', 'amount': amount,
                              'date': ride.request_date - timedelta(hours=random.randint(2, 40)),
                              'note': random.choice(['Recharge (Espèces)', 'Recharge (Carte bancaire)'])})
            balance -= ride.price
            moves.append({'client_id': client.id, 'move_type': 'payment', 'amount': -ride.price, 'ride_id': ride.id,
                          'date': ride.end_date, 'note': f'Course {ride.name}'})
    env['vtc.wallet.move'].create(moves)

    # ---------------- Versements : mois passés réglés, début du mois en cours à régler ----------------
    payouts = 0
    month = YEAR_START
    while month < TODAY.replace(day=1):
        last_day = month + relativedelta(months=1, days=-1)
        for driver in done.filtered(lambda r: month <= r.planned_date.date() <= last_day).driver_id:
            payout = env['vtc.payout'].create({
                'driver_id': driver.id, 'date_from': month, 'date_to': last_day,
                'payment_method': random.choice(['transfer', 'transfer', 'cash'])})
            if payout.ride_ids:
                payout.action_pay()
                payout.payment_date = last_day + timedelta(days=random.randint(1, 4))
                payouts += 1
            else:
                payout.unlink()
        month += relativedelta(months=1)
    if TODAY.day > 10:
        first, last = TODAY.replace(day=1), TODAY.replace(day=10)
        for driver in done.filtered(lambda r: first <= r.planned_date.date() <= last).driver_id[:8]:
            payout = env['vtc.payout'].create({'driver_id': driver.id, 'date_from': first, 'date_to': last})
            payouts += 1

    # ---------------- Entretien ----------------
    garages = ['Garage El Amen', 'Auto Service Charguia', 'Garage Central Ariana', 'Pneu Express Mégrine']
    costs = {'oil': (90, 160), 'tires': (320, 620), 'brakes': (150, 340), 'repair': (200, 900), 'cleaning': (15, 35)}
    all_vehicles = env['vtc.vehicle'].search([])
    for vehicle in all_vehicles:
        odometer = random.randint(20000, 90000)
        for _i in range(random.randint(1, 4)):
            kind = random.choice(list(costs))
            when = YEAR_START + timedelta(days=random.randint(0, total_days - 5))
            env['vtc.maintenance'].create({
                'vehicle_id': vehicle.id, 'maintenance_type': kind, 'garage': random.choice(garages),
                'odometer': odometer + (when - YEAR_START).days * 90, 'cost': random.randint(*costs[kind]),
                'date_planned': when, 'date_done': when + timedelta(days=random.randint(0, 2)), 'state': 'done'})
    for vehicle in random.sample(list(all_vehicles), 5):
        env['vtc.maintenance'].create({
            'vehicle_id': vehicle.id, 'maintenance_type': random.choice(['oil', 'tires', 'brakes']),
            'garage': random.choice(garages), 'date_planned': TODAY + timedelta(days=random.randint(2, 25))})
    env['vtc.maintenance'].create({
        'vehicle_id': new_drivers[12].vehicle_ids[0].id, 'maintenance_type': 'repair', 'garage': garages[0],
        'date_planned': TODAY, 'cost': 350, 'note': 'Bruit suspect à l\'avant, suspension à vérifier.'}).action_start()

    # ---------------- Réclamations ----------------
    issues = {
        'late': 'Le chauffeur est arrivé en retard.', 'behaviour': 'Le client signale un ton désagréable.',
        'driving': 'Conduite jugée trop rapide.', 'price': 'Le client pensait payer moins cher.',
        'vehicle': 'Climatisation en panne.', 'lost': 'Téléphone oublié dans la voiture.',
    }
    managers = env.ref('base.user_admin')
    complained = sorted(random.sample(list(done), min(22, len(done))), key=lambda r: r.request_date)
    for index, ride in enumerate(complained):
        kind = random.choice(list(issues))
        state = 'resolved' if index < len(complained) - 6 else random.choice(['new', 'in_progress'])
        refund = random.choice([0, 0, 5, 10]) if state == 'resolved' else 0
        received = ride.end_date + timedelta(hours=random.randint(1, 20))
        received = min(received, NOW)
        complaint = env['vtc.complaint'].create({
            'client_id': ride.client_id.id, 'ride_id': ride.id, 'category': kind, 'description': issues[kind],
            'priority': '1' if kind == 'driving' else '0', 'user_id': managers.id, 'state': state,
            'refund_amount': refund,
            'resolution': 'Client rappelé, excuses présentées.' if state == 'resolved' else False,
            'date_resolved': received + timedelta(days=1) if state == 'resolved' else False})
        if refund:
            env['vtc.wallet.move'].create({
                'client_id': ride.client_id.id, 'move_type': 'refund', 'amount': refund, 'ride_id': ride.id,
                'date': received + timedelta(days=1), 'note': f'Geste commercial {complaint.name}'})
        env.flush_all()
        env.cr.execute('UPDATE vtc_complaint SET create_date = %s WHERE id = %s', (received, complaint.id))

    # ---------------- En ce moment : courses en cours, demandes et réservations ----------------
    def live_ride(minutes, key, **extra):
        return env['vtc.ride'].create(dict(
            trip(), client_id=random.choice(regulars).id, category_id=cats[key].id,
            request_date=NOW - timedelta(minutes=minutes), payment_method=random.choice(['cash', 'card']), **extra))

    for index, key in enumerate(['eco', 'comfort', 'eco', 'comfort', 'eco']):
        ride = live_ride(12 + index * 4, key)
        ride.action_auto_assign()
        if index < 3:
            ride.action_start()
    for minutes, key in [(2, 'eco'), (5, 'comfort'), (14, 'eco'), (3, 'eco')]:
        live_ride(minutes, key)
    for _i in range(14):
        departure = datetime.combine(TODAY + timedelta(days=random.randint(1, 14)),
                                     time(random.choice([5, 6, 7, 8, 9, 13, 16, 17, 18]), random.choice([0, 15, 30, 45])))
        live_ride(random.randint(30, 600), random.choice(['eco', 'comfort', 'van']),
                  booking_type='scheduled', scheduled_date=departure)

    # À la connexion, l'administrateur arrive directement sur le tableau de bord VTC.
    managers.action_id = env.ref('vtc_management.action_vtc_dashboard_client').id

    env.cr.commit()
    print('RESULTAT :', ', '.join(f'{env[model].search_count([])} {label}' for model, label in [
        ('vtc.ride', 'courses'), ('vtc.driver', 'chauffeurs'), ('vtc.vehicle', 'véhicules'), ('vtc.client', 'clients'),
        ('vtc.wallet.move', 'mouvements de portefeuille'), ('vtc.payout', 'versements'),
        ('vtc.maintenance', 'entretiens'), ('vtc.complaint', 'réclamations'), ('vtc.promo', 'codes promo')]))


main()
