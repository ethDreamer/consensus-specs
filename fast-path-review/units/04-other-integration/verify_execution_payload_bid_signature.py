def verify_execution_payload_bid_signature(
    state: BeaconState, signed_bid: SignedExecutionPayloadBid
) -> bool:
    signing_root = compute_signing_root(
        signed_bid.message, get_domain(state, DOMAIN_BEACON_BUILDER)
    )
    # [Modified in PQ]
    pubkey = get_builder_xmss_pubkey(state, signed_bid.message.builder_index)
    return xmss_verify(pubkey, signing_root, signed_bid.signature)
