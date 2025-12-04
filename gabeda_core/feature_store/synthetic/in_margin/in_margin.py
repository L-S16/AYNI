def in_margin(in_price_total, in_cost_total, in_discount_total=0.0, in_commission_total=0.0):
    """
    Calculate margin with optional discount and commission adjustments.

    Margin = Revenue - Cost - Discount - Commission

    Note: Parameters with default values can be omitted from input if not available.
    """
    margin = in_price_total - in_cost_total
    if in_discount_total:
        margin -= in_discount_total
    if in_commission_total:
        margin -= in_commission_total
    return margin
