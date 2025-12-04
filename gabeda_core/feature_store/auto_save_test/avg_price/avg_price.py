def avg_price(quantity_sum: float, price_total_sum: float) -> float:
    """Average price calculation"""
    return price_total_sum / quantity_sum if quantity_sum > 0 else 0
