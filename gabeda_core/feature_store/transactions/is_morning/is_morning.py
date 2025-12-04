def is_morning(timestamp: pd.Timestamp) -> bool:
    hour = pd.Timestamp(timestamp).hour
    return 5 <= hour < 11
