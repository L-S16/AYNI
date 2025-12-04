def favorite_products(product_id, quantity):
    """
    Top 3 products purchased by customer this month.
    Formula: ARRAY_AGG(product_id ORDER BY quantity DESC LIMIT 3)

    Returns: Comma-separated string of top 3 product IDs
    """
    # Aggregate quantity by product
    product_totals = {}
    for pid, qty in zip(product_id, quantity):
        product_totals[pid] = product_totals.get(pid, 0) + qty

    # Sort by quantity and get top 3
    top_products = sorted(product_totals.items(), key=lambda x: x[1], reverse=True)[:3]

    # Return as comma-separated string
    return ','.join([pid for pid, qty in top_products])
