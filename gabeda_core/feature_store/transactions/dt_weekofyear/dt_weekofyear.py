def dt_weekofyear(timestamp: pd.Timestamp) -> int:
    return pd.Timestamp(timestamp).isocalendar().week
