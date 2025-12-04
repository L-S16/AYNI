def year(dt_year):
    """Extract year from first transaction of the day."""
    return dt_year[FIRST_VALUE]
