def is_weekend(timestamp: pd.Timestamp) -> bool:
    return pd.Timestamp(timestamp).dayofweek >= 5
