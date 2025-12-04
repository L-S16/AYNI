def weekday_vs_weekend_ratio(price_total, is_weekend):
    """
    Ratio comparing weekend sales to weekday sales.
    Formula: SUM(price_total WHERE is_weekend=True) / SUM(price_total WHERE is_weekend=False)

    Returns: Ratio value, or DEFAULT_FLOAT if weekday sales = 0
    """
    weekend_sales = np.sum(price_total[is_weekend == True])
    weekday_sales = np.sum(price_total[is_weekend == False])

    if weekday_sales == 0:
        return DEFAULT_FLOAT

    return round(weekend_sales / weekday_sales, 2)
