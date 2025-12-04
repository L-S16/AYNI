def transaction_mean(price_total_sum, trans_id_count):
    """
    Average revenue per transaction for this product on this day.
    Formula: price_total_sum / trans_id_count
    """
    if trans_id_count == 0:
        return DEFAULT_FLOAT
    return round(price_total_sum / trans_id_count, 2)
