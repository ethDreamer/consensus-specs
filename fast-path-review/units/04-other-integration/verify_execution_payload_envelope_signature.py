def verify_execution_payload_envelope_signature(
    state: BeaconState, signed_envelope: SignedExecutionPayloadEnvelope
) -> bool:
    builder_index = signed_envelope.message.builder_index
    # [Modified in PQ]
    if builder_index == BUILDER_INDEX_SELF_BUILD:
        validator_index = state.latest_block_header.proposer_index
        pubkey = get_validator_xmss_pubkey(state, validator_index)
    else:
        pubkey = get_builder_xmss_pubkey(state, builder_index)

    signing_root = compute_signing_root(
        signed_envelope.message, get_domain(state, DOMAIN_BEACON_BUILDER)
    )
    # [Modified in PQ]
    return xmss_verify(pubkey, signing_root, signed_envelope.signature)
