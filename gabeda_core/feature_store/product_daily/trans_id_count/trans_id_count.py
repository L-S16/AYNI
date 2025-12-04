def trans_id_count(trans_id):
    """
    Count unique transactions for this product on this day.
    Formula: COUNT(DISTINCT trans_id)
    """
    return len(np.unique(trans_id))
