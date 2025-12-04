def in_margin_with_discounts(in_price_total, in_cost_total, in_discount_total, in_commission_total):
    """Calculate net margin considering discounts and commissions."""
    return in_price_total - in_cost_total - in_discount_total - in_commission_total
