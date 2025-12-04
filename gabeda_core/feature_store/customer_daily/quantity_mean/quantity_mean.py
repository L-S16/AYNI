def quantity_mean(quantity):
    """
    Average items per transaction on this day.
    Formula: AVG(quantity)
    """
    return round(np.mean(quantity), 2)
