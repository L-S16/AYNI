def is_quarter_end(timestamp: pd.Timestamp) -> bool:
    return pd.Timestamp(timestamp).is_quarter_end
