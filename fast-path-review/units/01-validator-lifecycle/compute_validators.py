def compute_validators(pre: heze.BeaconState) -> Validators:
    """
    Return the validators with their XMSS public keys and VRF roots. An
    unregistered validator gets keys derived from its BLS public key and is
    exited.
    """
    epoch = heze.get_current_epoch(pre)
    registered = {
        registration.validator_index: registration.pq_data
        for registration in get_validator_pq_registrations(pre)
    }
    validators = Validators()
    for index, validator in enumerate(pre.validators):
        if ValidatorIndex(index) in registered:
            pq_data = registered[ValidatorIndex(index)]
            pubkey = XMSSPubkey(pq_data[:32])
            vrf_root = Root(pq_data[32:])
            exit_epoch = validator.exit_epoch
            withdrawable_epoch = validator.withdrawable_epoch
        else:
            pubkey = compute_legacy_xmss_pubkey(validator.pubkey)
            vrf_root = compute_legacy_vrf_root(validator.pubkey)
            exit_epoch = min(validator.exit_epoch, epoch)
            if validator.slashed:
                withdrawable_epoch = validator.withdrawable_epoch
            else:
                withdrawable_epoch = min(
                    validator.withdrawable_epoch,
                    Epoch(epoch + UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY),
                )
        validators.append(
            Validator(
                pubkey=pubkey,
                vrf_root=vrf_root,
                withdrawal_credentials=validator.withdrawal_credentials,
                effective_balance=validator.effective_balance,
                slashed=validator.slashed,
                activation_eligibility_epoch=validator.activation_eligibility_epoch,
                activation_epoch=validator.activation_epoch,
                exit_epoch=exit_epoch,
                withdrawable_epoch=withdrawable_epoch,
            )
        )
    return validators
