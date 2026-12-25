def migrate(cr, version):
    """Crée les colonnes de remise avant l'ORM.

    Sans cela, Odoo recalculerait le prix de toutes les courses existantes avec
    la grille tarifaire actuelle et réécrirait l'historique.
    """
    cr.execute("""
        ALTER TABLE vtc_ride ADD COLUMN IF NOT EXISTS discount_amount numeric;
        ALTER TABLE vtc_ride ADD COLUMN IF NOT EXISTS discount_label varchar;
        UPDATE vtc_ride SET discount_amount = 0 WHERE discount_amount IS NULL;
        ALTER TABLE vtc_ride ADD COLUMN IF NOT EXISTS driver_balance numeric;
        UPDATE vtc_ride
           SET driver_balance = CASE WHEN payment_method = 'cash' THEN -commission_amount ELSE driver_amount END
         WHERE driver_balance IS NULL;
    """)
