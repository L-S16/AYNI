def quarter(dt_quarter):
    """Extract quarter from first transaction of the day."""
    return dt_quarter[FIRST_VALUE]
