def weekofyear(dt_weekofyear):
    """Extract week of year from first transaction of the day."""
    return dt_weekofyear[FIRST_VALUE]
