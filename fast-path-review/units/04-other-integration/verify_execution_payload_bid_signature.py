def verify_execution_payload_bid_signature(
    state: BeaconState,
    signed_bid: SignedExecutionPayloadBid,
) -> bool:
    builder = state.builders[signed_bid.message.builder_index]
    signing_root = compute_signing_root(
        signed_bid.message, get_domain(state, DOMAIN_BEACON_BUILDER)
    )
    # [Modified in PQ:EIP8530]
    return xmss_verify(builder.pubkey, signing_root, signed_bid.signature)
