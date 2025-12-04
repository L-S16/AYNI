def product_id_vs_daily_count_pct(product_id_count: int, daily_attrs_product_id_count: int) -> float:
    """
    Calculate percentage deviation of hourly product count from daily product count.
    Formula: (hourly - daily) / daily * 100
    """
    if daily_attrs_product_id_count == 0:
        return DEFAULT_FLOAT
    return round((product_id_count - daily_attrs_product_id_count) / daily_attrs_product_id_count * 100, 2)
