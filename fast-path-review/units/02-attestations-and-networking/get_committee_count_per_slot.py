def get_committee_count_per_slot(state: BeaconState, epoch: Epoch) -> Uint64:
    """
    Return the number of committees in each slot for the given ``epoch``.
    """
    # [New in PQ:EIP8530]
    if len(X_COMMITTEE_COUNTS) > 0:
        stage = (epoch // 8) % len(X_COMMITTEE_COUNTS)
        return Uint64(X_COMMITTEE_COUNTS[stage])
    return max(
        Uint64(1),
        min(
            # [Modified in PQ:EIP8530]
            X_MAX_COMMITTEE_COUNT_PER_SLOT,
            Uint64(len(get_active_validator_indices(state, epoch)))
            // Uint64(SLOTS_PER_EPOCH)
            // TARGET_COMMITTEE_SIZE,
        ),
    )
