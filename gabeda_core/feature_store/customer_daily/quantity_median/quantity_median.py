def quantity_median(quantity):
    """
    Median items per transaction on this day.
    Formula: MEDIAN(quantity)
    """
    return round(np.median(quantity), 2)
