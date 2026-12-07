def process_validator_preregistration_request(
    state: BeaconState,
    request: ValidatorPreregistrationRequest,
) -> None:
    """
    Preregister ``request.pubkey`` with its withdrawal credentials and VRF
    root, unless the preregistrations are full or the key is already
    preregistered, a validator, or in a pending deposit.
    """
    if len(state.validator_preregistrations) >= PREREGISTRATIONS_LIMIT:
        return
    if get_validator_preregistration(state, request.pubkey) is not None:
        return
    if request.pubkey in [validator.pubkey for validator in state.validators]:
        return
    if is_pending_validator(state.pending_deposits, request.pubkey):
        return

    state.validator_preregistrations.append(
        ValidatorPreregistration(
            pubkey=request.pubkey,
            withdrawal_credentials=request.withdrawal_credentials,
            vrf_root=request.vrf_root,
            expiry_epoch=get_current_epoch(state) + PREREGISTRATION_EXPIRY_EPOCHS,
        )
    )
