def preferred_shopping_day(dt_weekday_name):
    """
    Most common shopping day of the week for this customer.
    Formula: MODE(weekday_name)

    Returns: Most frequent weekday name (e.g., 'Monday', 'Friday')
    """
    if len(dt_weekday_name) == 0:
        return 'Unknown'

    # Count occurrences of each weekday
    from collections import Counter
    day_counts = Counter(dt_weekday_name)

    # Return most common day
    most_common = day_counts.most_common(1)[0][0]
    return most_common
