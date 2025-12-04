def in_discount_total_from_gross(in_price_unit, in_quantity, in_price_total):
    """
    Calculate discount from the difference between gross and net price.
    Assumes in_price_total is net (after discount).
    """
    gross_total = in_price_unit * in_quantity
    return gross_total - in_price_total if gross_total > in_price_total else 0.0
