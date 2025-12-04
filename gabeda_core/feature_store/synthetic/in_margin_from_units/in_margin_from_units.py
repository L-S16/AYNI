def in_margin_from_units(in_price_unit, in_cost_unit, in_quantity):
    """Calculate margin from unit prices and quantity."""
    return (in_price_unit - in_cost_unit) * in_quantity
