def margin_unit(in_price_unit, in_cost_unit):
    margin_unit = in_price_unit - in_cost_unit
    return margin_unit if margin_unit >= 0.0 else DEFAULT_FLOAT
