def day_segment(timestamp):
    """
    Classify time of day based on hour.
    Formula: Morning (5-12), Afternoon (12-17), Evening (17-21), Night (21-5)
    """
    hour = pd.Timestamp(timestamp).hour
    if 5 <= hour < 12:
        return 'Morning'
    elif 12 <= hour < 17:
        return 'Afternoon'
    elif 17 <= hour < 21:
        return 'Evening'
    else:
        return 'Night'
