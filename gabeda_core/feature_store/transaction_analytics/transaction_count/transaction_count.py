def transaction_count(in_trans_id: str) -> int:
    """Count unique transactions (MODEL-SPECIFIC)"""
    return len(np.unique(in_trans_id))
