def verify_block_signature(state: BeaconState, signed_block: SignedBeaconBlock) -> bool:
    proposer_index = signed_block.message.proposer_index
    signing_root = compute_signing_root(
        signed_block.message, get_domain(state, DOMAIN_BEACON_PROPOSER)
    )
    # [Modified in PQ]
    pubkey = get_validator_xmss_pubkey(state, proposer_index)
    return xmss_verify(pubkey, signing_root, signed_block.signature)
