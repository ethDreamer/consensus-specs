def get_validator_xmss_pubkey(state: BeaconState, index: ValidatorIndex) -> XMSSPubkey:
    """
    Return the XMSS public key that the validator at ``index`` registered.
    """
    for registration in state.validator_pq_registrations:
        if registration.validator_index == index:
            return XMSSPubkey(registration.pq_data[:32])
    return XMSSPubkey()
