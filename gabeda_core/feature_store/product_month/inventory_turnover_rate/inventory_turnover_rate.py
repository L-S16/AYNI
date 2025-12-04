def inventory_turnover_rate(quantity, stock):
    """
    How many times inventory turned over in the month.
    Formula: total_units_sold / average_inventory_level

    Note: Uses current stock level as proxy for average inventory.
    A more accurate calculation would need beginning and ending inventory.
    """
    avg_stock = np.mean(stock)

    if avg_stock == 0:
        return DEFAULT_FLOAT

    total_sold = np.sum(quantity)
    return round(total_sold / avg_stock, 2)
