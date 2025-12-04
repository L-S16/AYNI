def weekly_unique_customers(customer_id):
    """
    Distinct count of unique customers in the week.
    Formula: COUNT(DISTINCT customer_id)
    """
    return len(np.unique(customer_id))
