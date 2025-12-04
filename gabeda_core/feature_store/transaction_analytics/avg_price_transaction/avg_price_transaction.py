def avg_price_transaction(quantity_sum: float, price_total_sum: float) -> float:
    """Average price per transaction (MODEL-SPECIFIC)"""
    return price_total_sum / quantity_sum if quantity_sum > 0 else 0
