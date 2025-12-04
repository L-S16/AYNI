def is_evening(timestamp: pd.Timestamp) -> bool:
    hour = pd.Timestamp(timestamp).hour
    return 17 <= hour < 22
