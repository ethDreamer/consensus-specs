def compute_validators(pre: heze.BeaconState) -> Validators:
    """
    Return the validators, with those that stay but do not sign moved to the
    reserve, and the other validators that did not register exited.
    """
    epoch = heze.get_current_epoch(pre)
    # A registered validator is not exiting or slashed and has compounding
    # withdrawal credentials, since Heze removes the registration on an exit
    registered = {registration.validator_index for registration in pre.validator_pq_registrations}
    # The registered validators that are active sign, up to the cap, largest
    # effective balance first and ties by lowest index
    ranked = sorted(
        [index for index in registered if heze.is_active_validator(pre.validators[index], epoch)],
        key=lambda index: (
            MAX_EFFECTIVE_BALANCE_ELECTRA - pre.validators[index].effective_balance,
            index,
        ),
    )
    signers = set(ranked[:MAX_ACTIVE_VALIDATORS])
    validators = Validators()
    for index, validator in enumerate(pre.validators):
        validator = validator.copy()
        if ValidatorIndex(index) in signers:
            pass
        elif ValidatorIndex(index) in registered:
            # Reserve, marked to fill seats freed after the fork
            validator.activation_eligibility_epoch = epoch
            validator.activation_epoch = FAR_FUTURE_EPOCH
        elif (
            heze.is_active_validator(validator, epoch)
            and validator.exit_epoch == FAR_FUTURE_EPOCH
            and heze.has_execution_withdrawal_credential(validator)
        ):
            # Reserve, never activated
            validator.activation_epoch = FAR_FUTURE_EPOCH
        else:
            # Exited
            validator.exit_epoch = min(validator.exit_epoch, epoch)
            if not validator.slashed:
                validator.withdrawable_epoch = min(
                    validator.withdrawable_epoch,
                    Epoch(epoch + UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY),
                )
        validators.append(validator)
    return validators
