def product_count(in_product_id: str) -> int:
    """Count unique products (MODEL-SPECIFIC)"""
    return len(np.unique(in_product_id))
