def customer_id_count(customer_id):
    """
    Count unique customers who purchased this product on this day.
    Formula: COUNT(DISTINCT customer_id)
    """
    return len(np.unique(customer_id))
