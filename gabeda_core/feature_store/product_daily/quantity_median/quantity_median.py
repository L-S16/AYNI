def quantity_median(quantity):
    """
    Median quantity per transaction for this product on this day.
    Formula: MEDIAN(quantity)
    """
    return round(np.median(quantity), 2)
