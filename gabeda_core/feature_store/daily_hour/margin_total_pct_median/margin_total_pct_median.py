def margin_total_pct_median(margin_total_pct, margin_total_valid):
    """Median valid margin percentage (excluding DEFAULT_FLOAT = -16.0)."""
    flag = (margin_total_pct != DEFAULT_FLOAT) & (margin_total_valid == True)
    select = margin_total_pct[flag]
    return round(np.median(select), 2) if len(select) > 0 else DEFAULT_FLOAT
