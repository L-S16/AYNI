def month(dt_month):
    """Extract month from first transaction of the day."""
    return dt_month[FIRST_VALUE]
