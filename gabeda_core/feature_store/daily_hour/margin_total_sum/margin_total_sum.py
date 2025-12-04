def margin_total_sum(margin_total, margin_total_pct, margin_total_valid):
    """Sum of valid margin totals (excluding DEFAULT_FLOAT cases)."""
    flag = (margin_total_pct != DEFAULT_FLOAT) & (margin_total_valid == True)
    select = margin_total[flag]
    return np.sum(select) if len(select) > 0 else DEFAULT_FLOAT
