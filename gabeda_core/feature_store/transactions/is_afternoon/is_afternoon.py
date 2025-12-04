def is_afternoon(timestamp: pd.Timestamp) -> bool:
    hour = pd.Timestamp(timestamp).hour
    return 12 <= hour < 17
