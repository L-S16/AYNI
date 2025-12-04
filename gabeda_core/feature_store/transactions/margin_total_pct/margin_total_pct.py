def margin_total_pct(in_price_total, in_cost_total):
    if pd.isna(in_price_total) or pd.isna(in_cost_total):
        return np.nan
    if abs(in_price_total) < 0.0:
        return 0.0
    margin_total_pct = round(((in_price_total - in_cost_total) / in_price_total) * 100.0, 2)
    return margin_total_pct if margin_total_pct >= 0.0 else DEFAULT_FLOAT
