def product_count(in_product_id: str) -> int:
    """Count of unique products (COMMON)"""
    return len(np.unique(in_product_id))
