def monthly_revenue(price_total):
    """
    Total revenue for the month.
    Formula: SUM(price_total) from transaction-level data

    Note: Could also aggregate from weekly_attrs.weekly_revenue,
          but using transaction-level data for consistency
    """
    return np.sum(price_total)
