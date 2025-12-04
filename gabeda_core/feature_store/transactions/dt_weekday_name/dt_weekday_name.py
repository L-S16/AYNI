def dt_weekday_name(timestamp: pd.Timestamp) -> str:
    return pd.Timestamp(timestamp).day_name()
