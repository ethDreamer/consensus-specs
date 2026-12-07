def get_validator_vrf_root(state: BeaconState, index: ValidatorIndex) -> Root:
    """
    Return the VRF root that the validator at ``index`` registered.
    """
    for registration in state.validator_pq_registrations:
        if registration.validator_index == index:
            return Root(registration.pq_data[32:])
    return Root()
