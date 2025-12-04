def is_year_start(timestamp: pd.Timestamp) -> bool:
    return pd.Timestamp(timestamp).is_year_start
