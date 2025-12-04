def is_night(timestamp: pd.Timestamp) -> bool:
    hour = pd.Timestamp(timestamp).hour
    return hour >= 22 or hour < 5
