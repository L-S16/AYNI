def trans_id_count(trans_id):
    """
    Number of transactions by customer on this day.
    Formula: COUNT(DISTINCT trans_id)
    """
    return len(np.unique(trans_id))
