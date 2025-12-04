def trans_id_count(trans_id):
    """Count total transactions completed on this day."""
    return len(np.unique(trans_id))
