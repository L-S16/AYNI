def product_id_count(product_id):
    """
    Count of unique products purchased by customer on this day.
    Formula: COUNT(DISTINCT product_id)
    """
    return len(np.unique(product_id))
