def avg_transaction_value(price_total_sum: float, transaction_count: int) -> float:
    """Average transaction value (COMMON)"""
    return price_total_sum / transaction_count if transaction_count > 0 else 0
