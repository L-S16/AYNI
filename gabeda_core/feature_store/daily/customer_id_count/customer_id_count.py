def customer_id_count(customer_id):
    """Count unique customers who made purchases on this day."""
    return len(np.unique(customer_id))
