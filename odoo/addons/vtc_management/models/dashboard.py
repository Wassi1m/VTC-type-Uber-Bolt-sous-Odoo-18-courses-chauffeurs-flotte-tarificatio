from datetime import timedelta

from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models

from .common import EXPIRY_WARNING_DAYS, local_day_start_utc
from .ride import ACTIVE_STATES, URGENT_WAIT_MIN

PERIOD_DAYS = {'today': 1, 'week': 7, 'month': 30}
MONTHS = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.']


class VtcDashboard(models.AbstractModel):
    """Prépare toutes les données du tableau de bord en un seul appel.

    Les recherches utilisent les droits de l'utilisateur connecté ; les montants de
    commission et de versement ne sont envoyés qu'aux administrateurs.
    """
    _name = 'vtc.dashboard'
    _description = 'Tableau de bord VTC'

    @api.model
    def get_data(self, period='week'):
        self = self.with_context(tz='Africa/Tunis')
        today = fields.Date.context_today(self)
        if period == 'year':
            start = today.replace(day=1) - relativedelta(months=11)
            previous_start = start - relativedelta(years=1)
        else:
            days = PERIOD_DAYS.get(period, 7)
            start = today - timedelta(days=days - 1)
            previous_start = start - timedelta(days=days)
        end = today + timedelta(days=1)
        is_manager = self.env.user.has_group('vtc_management.group_vtc_manager')
        domain = self._period_domain(start, end)
        return {
            'is_manager': is_manager,
            'kpis': self._get_kpis(domain, self._period_domain(previous_start, start), is_manager),
            'live': self._get_live(),
            'alerts': self._get_alerts(today, is_manager),
            'pending': self._get_pending(),
            'revenue': self._get_revenue(domain, start, today, period),
            'hours': self._get_hours(domain),
            'categories': self._get_categories(domain),
            'drivers': self._get_top_drivers(domain),
        }

    # ------------------------------------------------------------------
    @api.model
    def _period_domain(self, start, end):
        return [('planned_date', '>=', local_day_start_utc(start)), ('planned_date', '<', local_day_start_utc(end))]

    @api.model
    def _get_totals(self, domain):
        states = {state: (count, price or 0.0, commission or 0.0)
                  for state, count, price, commission in self.env['vtc.ride']._read_group(
                      domain, ['state'], ['__count', 'price:sum', 'commission_amount:sum'])}
        done, revenue, commission = states.get('done', (0, 0.0, 0.0))
        cancelled = states.get('cancelled', (0,))[0]
        closed = done + cancelled
        ratings = [(int(rating or 0), count) for rating, count in self.env['vtc.ride']._read_group(
            domain + [('state', '=', 'done')], ['rating'], ['__count'])]
        rated = sum(count for rating, count in ratings if rating)
        return {
            'revenue': revenue,
            'done': done,
            'commission': commission,
            'average': revenue / done if done else 0.0,
            'cancel_rate': 100.0 * cancelled / closed if closed else 0.0,
            'rating': sum(rating * count for rating, count in ratings) / rated if rated else 0.0,
        }

    @api.model
    def _get_kpis(self, domain, previous_domain, is_manager):
        current, previous = self._get_totals(domain), self._get_totals(previous_domain)

        def rides(name, extra):
            return self._action(name, 'vtc.ride', domain + extra)

        done = [('state', '=', 'done')]
        kpis = [
            ('revenue', _("Chiffre d'affaires"), 'money', True, rides(_('Courses terminées'), done)),
            ('done', _('Courses terminées'), 'int', True, rides(_('Courses terminées'), done)),
            ('average', _('Prix moyen'), 'money', True, rides(_('Courses terminées'), done)),
            ('rating', _('Note clients'), 'rating', True,
             rides(_('Courses notées'), done + [('rating', 'not in', (False, '0'))])),
            ('cancel_rate', _("Taux d'annulation"), 'percent', False,
             rides(_('Courses annulées'), [('state', '=', 'cancelled')])),
        ]
        if is_manager:
            kpis.insert(1, ('commission', _('Commission plateforme'), 'money', True,
                            rides(_('Courses terminées'), done)))
        result = []
        for key, label, kind, up_is_good, action in kpis:
            before, now = previous[key], current[key]
            delta = 100.0 * (now - before) / before if before and kind in ('money', 'int') else None
            result.append({
                'key': key, 'label': label, 'kind': kind, 'value': now, 'delta': delta,
                'good': delta is not None and (delta >= 0) == up_is_good, 'action': action,
            })
        return result

    @api.model
    def _get_live(self):
        Ride, Driver, Vehicle = self.env['vtc.ride'], self.env['vtc.driver'], self.env['vtc.vehicle']
        pending = [('state', '=', 'requested'), ('booking_type', '=', 'now')]
        booked = [('state', '=', 'requested'), ('booking_type', '=', 'scheduled')]
        active = [('state', 'in', ACTIVE_STATES)]
        online = [('state', '=', 'online')]
        available = [('state', '=', 'available')]
        return [
            {'label': _('Demandes à affecter'), 'icon': 'fa-bell-o', 'value': Ride.search_count(pending),
             'action': self._action(_('Demandes à affecter'), 'vtc.ride', pending)},
            {'label': _('Courses en cours'), 'icon': 'fa-road', 'value': Ride.search_count(active),
             'action': self._action(_('Courses en cours'), 'vtc.ride', active)},
            {'label': _('Réservations à venir'), 'icon': 'fa-calendar', 'value': Ride.search_count(booked),
             'action': self._action(_('Réservations à venir'), 'vtc.ride', booked)},
            {'label': _('Chauffeurs libres'), 'icon': 'fa-id-card-o', 'value': Driver.search_count(online),
             'action': self._action(_('Chauffeurs en ligne'), 'vtc.driver', online)},
            {'label': _('Véhicules disponibles'), 'icon': 'fa-car', 'value': Vehicle.search_count(available),
             'action': self._action(_('Véhicules disponibles'), 'vtc.vehicle', available)},
        ]

    @api.model
    def _get_alerts(self, today, is_manager):
        """Points à traiter, du plus grave au moins grave. Les compteurs à zéro sont masqués."""
        soon = today + timedelta(days=EXPIRY_WARNING_DAYS)
        now = fields.Datetime.now()
        candidates = [
            ('danger', _('Demandes en attente depuis plus de %s min', URGENT_WAIT_MIN), 'vtc.ride', [
                ('state', '=', 'requested'), ('booking_type', '=', 'now'),
                ('request_date', '<=', now - timedelta(minutes=URGENT_WAIT_MIN))]),
            ('danger', _('Permis de conduire expirés'), 'vtc.driver', [('license_expiry', '<', today)]),
            ('danger', _('Véhicules avec assurance ou visite technique expirée'), 'vtc.vehicle', [
                '|', ('insurance_expiry', '<', today), ('inspection_expiry', '<', today)]),
            ('danger', _('Entretiens en retard'), 'vtc.maintenance', [
                ('state', '=', 'planned'), ('date_planned', '<', today)]),
            ('warning', _('Réclamations à traiter'), 'vtc.complaint', [('state', '!=', 'resolved')]),
            ('warning', _('Réservations dans les 2 prochaines heures'), 'vtc.ride', [
                ('state', '=', 'requested'), ('booking_type', '=', 'scheduled'),
                ('planned_date', '<=', now + timedelta(hours=2))]),
            ('warning', _('Permis à renouveler sous %s jours', EXPIRY_WARNING_DAYS), 'vtc.driver', [
                ('license_expiry', '>=', today), ('license_expiry', '<=', soon)]),
            ('warning', _('Véhicules : documents à renouveler sous %s jours', EXPIRY_WARNING_DAYS), 'vtc.vehicle', [
                '|', '&', ('insurance_expiry', '>=', today), ('insurance_expiry', '<=', soon),
                '&', ('inspection_expiry', '>=', today), ('inspection_expiry', '<=', soon)]),
        ]
        if is_manager:
            candidates.append(('info', _('Versements chauffeurs à régler'), 'vtc.payout', [('state', '=', 'draft')]))
        alerts = []
        for level, label, model, domain in candidates:
            count = self.env[model].search_count(domain)
            if count:
                alerts.append({'level': level, 'label': label, 'count': count,
                               'action': self._action(label, model, domain)})
        return alerts

    @api.model
    def _get_pending(self):
        rides = self.env['vtc.ride'].search([('state', '=', 'requested')], order='planned_date', limit=6)
        return [{
            'id': r.id, 'name': r.name, 'client': r.client_id.name, 'category': r.category_id.name,
            'pickup': r.pickup, 'destination': r.destination, 'price': r.price,
            'timing': r.timing_label or '', 'urgent': r.is_urgent, 'can_dispatch': r.can_dispatch,
        } for r in rides]

    @api.model
    def _get_revenue(self, domain, start, today, period):
        """Chiffre d'affaires par jour (ou par mois sur 12 mois), jours sans course compris."""
        monthly = period == 'year'
        granularity = 'month' if monthly else 'day'
        data = {fields.Date.to_date(day): (price or 0.0, count) for day, price, count in self.env['vtc.ride']._read_group(
            domain + [('state', '=', 'done')], [f'planned_date:{granularity}'], ['price:sum', '__count'])}
        points, day = [], start
        while day <= today:
            price, count = data.get(day, (0.0, 0))
            label = f'{MONTHS[day.month - 1]} {day:%y}' if monthly else f'{day:%d/%m}'
            points.append({'label': label, 'value': round(price, 3), 'count': count})
            day += relativedelta(months=1) if monthly else timedelta(days=1)
        return points

    @api.model
    def _get_hours(self, domain):
        """Nombre de demandes par heure de départ (toutes courses sauf annulées)."""
        data = dict(self.env['vtc.ride']._read_group(
            domain + [('state', '!=', 'cancelled')], ['planned_date:hour_number'], ['__count']))
        return [{'label': f'{hour} h', 'value': data.get(hour, 0)} for hour in range(24)]

    @api.model
    def _get_categories(self, domain):
        rows = self.env['vtc.ride']._read_group(
            domain + [('state', '=', 'done')], ['category_id'], ['price:sum', '__count'], order='price:sum desc')
        top = max((price for _cat, price, _count in rows), default=0.0) or 1.0
        return [{'id': cat.id, 'name': cat.name, 'revenue': price, 'count': count,
                 'share': 100.0 * price / top} for cat, price, count in rows]

    @api.model
    def _get_top_drivers(self, domain):
        rows = self.env['vtc.ride']._read_group(
            domain + [('state', '=', 'done'), ('driver_id', '!=', False)],
            ['driver_id'], ['price:sum', '__count'], order='price:sum desc', limit=5)
        return [{'id': driver.id, 'name': driver.name, 'rating': driver.rating,
                 'revenue': price, 'count': count} for driver, price, count in rows]

    @api.model
    def _action(self, name, model, domain):
        """Action « ouvrir la liste » exécutable telle quelle par l'interface."""
        return {
            'type': 'ir.actions.act_window', 'name': name, 'res_model': model, 'domain': domain,
            'views': [[False, 'list'], [False, 'form']],
        }
