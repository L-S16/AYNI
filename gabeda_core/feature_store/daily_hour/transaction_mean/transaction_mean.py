def transaction_mean(price_total_sum, trans_id_count):
    """
    Average spend per transaction.
    Formula: price_total_sum / trans_id_count
    """
    if trans_id_count == 0:
        return DEFAULT_FLOAT
    return round(np.mean(price_total_sum / trans_id_count), 2)
