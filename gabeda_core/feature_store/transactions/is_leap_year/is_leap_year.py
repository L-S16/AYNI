def is_leap_year(timestamp: pd.Timestamp) -> bool:
    return pd.Timestamp(timestamp).is_leap_year
