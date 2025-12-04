def trans_id_vs_daily_count_pct(trans_id_count: int, daily_attrs_trans_id_count: int) -> float:
    """
    Calculate percentage deviation of hourly transaction count from daily transaction count.
    Formula: (hourly - daily) / daily * 100
    """
    if daily_attrs_trans_id_count == 0:
        return DEFAULT_FLOAT
    return round((trans_id_count - daily_attrs_trans_id_count) / daily_attrs_trans_id_count * 100, 2)
