def quantity_mean(quantity):
    """
    Average quantity per transaction for this product on this day.
    Formula: AVG(quantity)
    """
    return round(np.mean(quantity), 2)
