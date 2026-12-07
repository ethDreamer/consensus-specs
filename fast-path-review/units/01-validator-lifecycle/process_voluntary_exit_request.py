def process_voluntary_exit_request(state: BeaconState, request: VoluntaryExitRequest) -> None:
    """
    Initiate the exit of the validator that registered ``request.pubkey`` if
    it can exit.
    """
    validator_indices = [
        registration.validator_index
        for registration in state.validator_pq_registrations
        if XMSSPubkey(registration.pq_data[:32]) == request.pubkey
    ]
    if len(validator_indices) == 0:
        return
    index = validator_indices[0]
    validator = state.validators[index]

    # A validator in the reserve exits at the next epoch
    if initiate_reserve_exit(state, index):
        return
    # A replaced validator exits as an active validator does
    if not (
        is_active_validator(validator, get_current_epoch(state)) or is_replaced_validator(validator)
    ):
        return
    if validator.exit_epoch != FAR_FUTURE_EPOCH:
        return
    if get_current_epoch(state) < validator.activation_epoch + SHARD_COMMITTEE_PERIOD:
        return
    if get_pending_balance_to_withdraw(state, index) != 0:
        return

    initiate_validator_exit(state, index)
