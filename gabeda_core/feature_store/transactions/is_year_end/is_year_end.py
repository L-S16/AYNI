def is_year_end(timestamp: pd.Timestamp) -> bool:
    return pd.Timestamp(timestamp).is_year_end
