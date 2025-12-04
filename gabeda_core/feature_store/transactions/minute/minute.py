def minute(timestamp: pd.Timestamp) -> int:
    return pd.Timestamp(timestamp).minute
