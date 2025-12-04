def margin_unit_valid(margin_unit_pct, in_cost_unit, in_price_unit):
    if pd.isna(margin_unit_pct) or pd.isna(in_cost_unit) or pd.isna(in_price_unit):
        return False
    return margin_unit_pct >= 0.0 and in_cost_unit >= 0.0 and in_price_unit >= 0.0
