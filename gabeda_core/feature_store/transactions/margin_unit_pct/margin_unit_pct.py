def margin_unit_pct(in_price_unit, in_cost_unit):
    if pd.isna(in_price_unit) or pd.isna(in_cost_unit):
        return np.nan
    if abs(in_price_unit) < 0.0:
        return 0.0
    margin_unit_pct = round(((in_price_unit - in_cost_unit) / in_price_unit) * 100.0, 2)
    return margin_unit_pct if margin_unit_pct >= 0.0 else DEFAULT_FLOAT
