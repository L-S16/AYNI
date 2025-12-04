def sales_velocity(quantity, dt_date):
    """
    Average units sold per day in the month.
    Formula: total_units_sold / COUNT(DISTINCT operating_days)

    Note: Uses unique dates with sales (excludes days without sales)
    """
    operating_days = len(np.unique(dt_date))
    if operating_days == 0:
        return DEFAULT_FLOAT

    total_units = np.sum(quantity)
    return round(total_units / operating_days, 2)
