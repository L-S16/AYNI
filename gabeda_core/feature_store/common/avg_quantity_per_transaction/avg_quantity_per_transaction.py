def avg_quantity_per_transaction(quantity_sum: float, transaction_count: int) -> float:
    """Average quantity per transaction (COMMON)"""
    return quantity_sum / transaction_count if transaction_count > 0 else 0
