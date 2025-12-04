def margin_total_median(margin_total, margin_total_pct, margin_total_valid):
    """Median profit margin per transaction on this day."""
    flag = (margin_total_pct != DEFAULT_FLOAT) & (margin_total_valid == True)
    select = margin_total[flag]
    return round(np.median(select), 2) if len(select) > 0 else DEFAULT_FLOAT
