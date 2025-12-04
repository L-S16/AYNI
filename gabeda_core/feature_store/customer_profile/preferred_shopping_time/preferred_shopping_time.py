def preferred_shopping_time(hour):
    """
    Most common time segment when customer shops.
    Formula: MODE(time_segment) based on hour

    Returns: 'Morning' (5-12), 'Afternoon' (12-17), 'Evening' (17-21), 'Night' (21-5)
    """
    if len(hour) == 0:
        return 'Unknown'

    # Convert hours to time segments
    time_segments = []
    for h in hour:
        if 5 <= h < 12:
            time_segments.append('Morning')
        elif 12 <= h < 17:
            time_segments.append('Afternoon')
        elif 17 <= h < 21:
            time_segments.append('Evening')
        else:
            time_segments.append('Night')

    # Find most common segment
    from collections import Counter
    segment_counts = Counter(time_segments)

    most_common = segment_counts.most_common(1)[0][0]
    return most_common
