def is_month_start(timestamp: pd.Timestamp) -> bool:
    return pd.Timestamp(timestamp).is_month_start
