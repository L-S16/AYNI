def avg_price_per_unit(quantity_sum: float, price_total_sum: float) -> float:
    """Average price per unit (COMMON)"""
    return price_total_sum / quantity_sum if quantity_sum > 0 else 0
