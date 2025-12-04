def weekday_name(dt_weekday_name):
    """
    Get weekday name (takes first value since all rows in group have same date).
    Formula: FIRST(dt_weekday_name)
    """
    return dt_weekday_name[FIRST_VALUE]
