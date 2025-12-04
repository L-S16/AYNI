def margin_total_pct_min(margin_total_pct, margin_total_valid):
    """Minimum valid margin percentage (excluding DEFAULT_FLOAT = -16.0)."""
    flag = (margin_total_pct != DEFAULT_FLOAT) & (margin_total_valid == True)
    select = margin_total_pct[flag]
    return round(np.min(select), 2) if len(select) > 0 else DEFAULT_FLOAT
