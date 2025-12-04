def is_month_end(timestamp: pd.Timestamp) -> bool:
    return pd.Timestamp(timestamp).is_month_end
