def dt_weekday(timestamp: pd.Timestamp) -> int:
    return pd.Timestamp(timestamp).dayofweek
