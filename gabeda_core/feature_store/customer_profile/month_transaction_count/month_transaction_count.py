def month_transaction_count(trans_id):
    """
    Number of transactions by customer in current month.
    Formula: COUNT(DISTINCT trans_id)
    """
    return len(np.unique(trans_id))
