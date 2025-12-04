def price_total_mean(price_total):
    """
    Average transaction amount on this day.
    Formula: AVG(price_total)
    """
    return round(np.mean(price_total), 2)
