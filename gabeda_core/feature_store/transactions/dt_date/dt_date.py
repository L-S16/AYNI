def dt_date(dt_year: int, dt_month: int, dt_day: int) -> str:
    """Convert year, month, day to numeric date format YYYYMMDD."""
    return str(int(dt_year * 10000 + dt_month * 100 + dt_day))
