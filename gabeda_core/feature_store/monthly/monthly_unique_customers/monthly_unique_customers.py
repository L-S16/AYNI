def monthly_unique_customers(customer_id):
    """
    Distinct customers who purchased during the month.
    Formula: COUNT(DISTINCT customer_id)

    Note: Cannot sum from weekly or daily (would double-count)
    """
    return len(np.unique(customer_id))
