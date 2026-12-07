def on_attestation(
    store: Store,
    attestation: Attestation,
    # [Modified in PQ:EIP8530]
    # Removed `is_from_block`
    # [New in PQ:EIP8530]
    block_root: Root | None = None,
) -> None:
    """
    Run ``on_attestation`` upon receiving a new attestation from either within
    a block or directly on the wire. ``block_root`` is the root of the block
    that includes the attestation, if any.

    An ``attestation`` that is asserted as invalid may be valid at a later time,
    consider scheduling it for later processing in such case.
    """
    # [Modified in PQ:EIP8530]
    validate_on_attestation(store, attestation, block_root is not None)

    # [New in PQ:EIP8530]
    if block_root is not None:
        target = attestation.data.target
        block_dependent_root = get_shuffling_dependent_root(store, block_root, target.epoch)
        target_dependent_root = get_shuffling_dependent_root(store, target.root, target.epoch)
        assert block_dependent_root == target_dependent_root

    store_target_checkpoint_state(store, attestation.data.target)

    target_state = store.checkpoint_states[attestation.data.target]
    # [Modified in PQ:EIP8530]
    attesting_indices = sorted(get_attesting_indices(target_state, attestation))
    assert len(attesting_indices) > 0

    # [Modified in PQ:EIP8530]
    update_latest_messages(store, attesting_indices, attestation)
