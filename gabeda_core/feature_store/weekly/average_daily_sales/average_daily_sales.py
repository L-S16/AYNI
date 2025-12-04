def average_daily_sales(daily_attrs_price_total_sum):
    """
    Average revenue per day in the week.
    Formula: AVG(price_total_sum) from daily_attrs external data

    Note: daily_attrs_price_total_sum comes from daily_attrs joined via external_data
          External columns are prefixed with dataset name: daily_attrs_*
    """
    return round(np.mean(daily_attrs_price_total_sum), 2)
