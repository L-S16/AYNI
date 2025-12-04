def ticket_size_cat(in_price_total):
    """
    Categorize transaction by ticket size.
    Formula: Low (<10k), Medium (10k-50k), High (>50k)
    """
    if pd.isna(in_price_total):
        return 'Unknown'
    if in_price_total < 10000:
        return 'Low'
    elif in_price_total < 50000:
        return 'Medium'
    else:
        return 'High'
