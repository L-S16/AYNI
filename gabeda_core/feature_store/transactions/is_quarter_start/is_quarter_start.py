def is_quarter_start(timestamp: pd.Timestamp) -> bool:
    return pd.Timestamp(timestamp).is_quarter_start
