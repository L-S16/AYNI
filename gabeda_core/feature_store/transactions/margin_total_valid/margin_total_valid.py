def margin_total_valid(margin_total_pct, in_cost_total, in_price_total):
    if pd.isna(margin_total_pct) or pd.isna(in_cost_total) or pd.isna(in_price_total):
        return False
    return margin_total_pct >= 0.0 and in_cost_total >= 0.0 and in_price_total >= 0.0
