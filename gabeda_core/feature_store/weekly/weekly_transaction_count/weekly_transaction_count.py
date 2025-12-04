def weekly_transaction_count(trans_id):
    """
    Total number of unique transactions in the week.
    Formula: COUNT(DISTINCT trans_id)
    """
    return len(np.unique(trans_id))
