def weekly_revenue(price_total):
    """
    Sum of daily sales amounts for the entire week.
    Formula: SUM(price_total) from transaction-level data
    """
    return np.sum(price_total)
