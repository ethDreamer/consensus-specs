def get_builder_xmss_pubkey(state: BeaconState, builder_index: BuilderIndex) -> XMSSPubkey:
    """
    Return the XMSS public key that the builder at ``builder_index`` registered.
    """
    builder_pubkey = state.builders[builder_index].pubkey
    for registration in state.builder_pq_registrations:
        if registration.builder_pubkey == builder_pubkey:
            return XMSSPubkey(registration.pq_data)
    return XMSSPubkey()
