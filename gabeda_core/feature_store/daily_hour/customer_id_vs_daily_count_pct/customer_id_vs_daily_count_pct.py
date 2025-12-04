def customer_id_vs_daily_count_pct(customer_id_count: int, daily_attrs_customer_id_count: int) -> float:
    """
    Calculate percentage deviation of hourly customer count from daily customer count.
    Formula: (hourly - daily) / daily * 100
    """
    if daily_attrs_customer_id_count == 0:
        return DEFAULT_FLOAT
    return round((customer_id_count - daily_attrs_customer_id_count) / daily_attrs_customer_id_count * 100, 2)
