def margin_total(in_price_total, in_cost_total):
    margin_total = in_price_total - in_cost_total
    return margin_total if margin_total >= 0.0 else DEFAULT_FLOAT
