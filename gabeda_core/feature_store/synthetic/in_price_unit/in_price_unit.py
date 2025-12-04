def in_price_unit(in_price_total, in_quantity):
    """Calculate unit price from total price and quantity."""
    return in_price_total / in_quantity if in_quantity != 0 else 0.0
