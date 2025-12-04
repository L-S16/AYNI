def transaction_count(in_trans_id: str) -> int:
    """Count of unique transactions (COMMON)"""
    return len(np.unique(in_trans_id))
