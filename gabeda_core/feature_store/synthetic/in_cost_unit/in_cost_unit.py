def in_cost_unit(in_cost_total, in_quantity):
    """Calculate unit cost from total cost and quantity."""
    return in_cost_total / in_quantity if in_quantity != 0 else 0.0
