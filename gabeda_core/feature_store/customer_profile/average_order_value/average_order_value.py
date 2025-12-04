def average_order_value(price_total, trans_id):
    """
    Average spend per transaction for this month.
    Formula: month_total_spent / month_transaction_count
    """
    total_spent = np.sum(price_total)
    transaction_count = len(np.unique(trans_id))

    if transaction_count == 0:
        return DEFAULT_FLOAT

    return round(total_spent / transaction_count, 2)
