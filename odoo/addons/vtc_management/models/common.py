"""Constantes et petites fonctions partagées par les modèles du module."""
from datetime import datetime, time, timedelta

import pytz

TUNIS_TZ = pytz.timezone('Africa/Tunis')
EXPIRY_WARNING_DAYS = 30        # un document est « bientôt expiré » 30 jours avant l'échéance

DOCUMENT_STATUS = [
    ('ok', 'À jour'),
    ('soon', 'Expire bientôt'),
    ('expired', 'Expiré'),
]


def local_day_start_utc(day):
    """Minuit (heure de Tunis) du jour donné, exprimé en UTC naïf comme en base."""
    return TUNIS_TZ.localize(datetime.combine(day, time.min)).astimezone(pytz.utc).replace(tzinfo=None)


def document_status(dates, today):
    """Statut global d'une liste de dates d'expiration (les dates vides sont ignorées)."""
    dates = [d for d in dates if d]
    if any(d < today for d in dates):
        return 'expired'
    if any(d <= today + timedelta(days=EXPIRY_WARNING_DAYS) for d in dates):
        return 'soon'
    return 'ok'
