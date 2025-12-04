def timestamp(in_dt) -> pd.Timestamp:
    """Convert datetime input to pd.Timestamp to ensure all datetime attributes are accessible."""
    if isinstance(in_dt, pd.Timestamp):
        return in_dt
    return pd.Timestamp(in_dt)
