def price_total_median(price_total):
    """
    Median transaction amount on this day.
    Formula: MEDIAN(price_total)
    """
    return round(np.median(price_total), 2)
