def process_validator_preregistration_request(
    state: BeaconState, request: ValidatorPreregistrationRequest
) -> None:
    """
    Preregister ``request.pubkey`` with its withdrawal credentials and VRF
    root, unless the preregistrations are full or the key is already
    preregistered, registered, the name of a validator, or in a pending deposit.
    """
    if len(state.validator_preregistrations) >= VALIDATOR_PREREGISTRATIONS_LIMIT:
        return
    if get_validator_preregistration(state, request.pubkey) is not None:
        return
    registered_pubkeys = [
        registration.pq_data[:32] for registration in state.validator_pq_registrations
    ]
    if request.pubkey in registered_pubkeys:
        return
    deposit_pubkey = BLSPubkey(XMSS_DEPOSIT_PREFIX + request.pubkey)
    if deposit_pubkey in [validator.pubkey for validator in state.validators]:
        return
    if deposit_pubkey in [deposit.pubkey for deposit in state.pending_deposits]:
        return

    state.validator_preregistrations.append(
        ValidatorPreregistration(
            pubkey=request.pubkey,
            withdrawal_credentials=request.withdrawal_credentials,
            vrf_root=request.vrf_root,
            expiry_epoch=get_current_epoch(state) + PREREGISTRATION_EXPIRY_EPOCHS,
        )
    )
