def in_discount_total_from_rate(in_price_total, in_discount_rate):
    """Calculate discount from price and discount rate (e.g., 0.10 for 10%)."""
    # Note: This assumes in_price_total is BEFORE discount
    return in_price_total * in_discount_rate
