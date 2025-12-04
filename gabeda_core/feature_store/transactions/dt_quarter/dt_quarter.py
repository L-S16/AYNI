def dt_quarter(timestamp: pd.Timestamp) -> int:
    return pd.Timestamp(timestamp).quarter
