def peak_sales_day(dt_date, daily_attrs_price_total_sum):
    """
    The date with highest sales amount in the week.
    Formula: dt_date[ARGMAX(price_total_sum)] from daily_attrs

    Returns: Date in YYYYMMDD format (integer)

    Note: dt_date is the JOIN KEY, so it's NOT prefixed (see groupby.py:239)
          Other external columns ARE prefixed: daily_attrs_*
    """
    peak_idx = np.argmax(daily_attrs_price_total_sum)
    return dt_date[peak_idx]
