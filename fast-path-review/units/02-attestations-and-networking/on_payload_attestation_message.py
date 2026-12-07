def on_payload_attestation_message(
    store: Store,
    ptc_message: PayloadAttestationMessage,
    # [Modified in PQ:EIP8530]
    # Removed `is_from_block`
) -> None:
    """
    Run ``on_payload_attestation_message`` upon receiving a new payload
    attestation message.
    """
    data = ptc_message.data

    assert data.beacon_block_root in store.block_states
    state = store.block_states[data.beacon_block_root]

    if data.slot != state.slot:
        return

    ptc_indices = []
    ptc = get_ptc(state, data.slot)
    for ptc_index, validator_index in enumerate(ptc):
        if validator_index == ptc_message.validator_index:
            ptc_indices.append(ptc_index)

    assert len(ptc_indices) > 0

    # [Modified in PQ:EIP8530]
    assert data.slot == get_current_slot(store)
    # [New in PQ:EIP8530]
    domain = get_domain(state, DOMAIN_PTC_ATTESTER, compute_epoch_at_slot(data.slot))
    signing_root = compute_signing_root(data, domain)
    pubkey = state.validators[ptc_message.validator_index].pubkey
    # [Modified in PQ:EIP8530]
    assert xmss_verify(pubkey, signing_root, ptc_message.signature)

    payload_timeliness_vote = store.payload_timeliness_vote[data.beacon_block_root]
    payload_data_availability_vote = store.payload_data_availability_vote[data.beacon_block_root]
    for ptc_index in ptc_indices:
        payload_timeliness_vote[ptc_index] = data.payload_present
        payload_data_availability_vote[ptc_index] = data.blob_data_available
