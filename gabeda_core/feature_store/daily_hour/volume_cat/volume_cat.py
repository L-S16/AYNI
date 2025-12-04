def volume_cat(in_quantity):
    """
    Categorize transaction by quantity.
    Formula: Unit (<3), Multiple (3-5), Massive (>5)
    """
    if in_quantity < 3:
        return 'Unit'
    elif in_quantity < 6:
        return 'Multiple'
    else:
        return 'Massive'
