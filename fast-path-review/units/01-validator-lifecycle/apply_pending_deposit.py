def apply_pending_deposit(state: BeaconState, deposit: PendingDeposit) -> None:
    """
    Applies ``deposit`` to the ``state`` without creating validators with BLS withdrawal credentials.
    """
    # [New in PQ]
    current_epoch = get_current_epoch(state)
    validator_pubkeys = [validator.pubkey for validator in state.validators]
    if deposit.pubkey in validator_pubkeys:
        validator_index = ValidatorIndex(validator_pubkeys.index(deposit.pubkey))
        increase_balance(state, validator_index, deposit.amount)
        # [New in PQ]
        validator = state.validators[validator_index]
        if not is_refill_candidate(state, validator):
            return
        balance = state.balances[validator_index]
        max_effective_balance = (
            MAX_EFFECTIVE_BALANCE_ELECTRA
            if has_compounding_withdrawal_credential(validator)
            else MIN_ACTIVATION_BALANCE
        )
        effective_balance = min(
            balance - balance % EFFECTIVE_BALANCE_INCREMENT, max_effective_balance
        )
        replace_smallest_active_validator(state, validator_index, effective_balance)
        return

    # Do not create validators with BLS withdrawal credentials
    if deposit.withdrawal_credentials[:1] == BLS_WITHDRAWAL_PREFIX:
        return
    # [New in PQ]
    is_xmss_deposit = deposit.pubkey[:16] == XMSS_DEPOSIT_PREFIX
    # Verify the deposit signature (proof of possession) which is not checked by the deposit contract
    # [Modified in PQ]
    if not is_xmss_deposit and not is_valid_deposit_signature(
        deposit.pubkey, deposit.withdrawal_credentials, deposit.amount, deposit.signature
    ):
        return
    # [New in PQ]
    index = get_index_for_new_validator(state)
    add_validator_to_registry(state, deposit.pubkey, deposit.withdrawal_credentials, deposit.amount)
    # [New in PQ]
    validator = state.validators[index]
    if is_xmss_deposit:
        xmss_pubkey = XMSSPubkey(deposit.pubkey[16:])
        registered_pubkeys = [
            XMSSPubkey(registration.pq_data[:32])
            for registration in state.validator_pq_registrations
        ]
        if (
            xmss_pubkey not in registered_pubkeys
            and validator.effective_balance >= MIN_ACTIVATION_BALANCE
            and replace_smallest_active_validator(state, index, validator.effective_balance)
        ):
            # Not in the reserve before its activation epoch
            validator.activation_eligibility_epoch = current_epoch + 1
            pq_data = Bytes64(xmss_pubkey + deposit.signature[:32])
            state.validator_pq_registrations.append(
                ValidatorPQRegistration(validator_index=index, pq_data=pq_data)
            )
            return
    # Every other new validator is exited at once
    validator.exit_epoch = current_epoch
    validator.withdrawable_epoch = current_epoch + MIN_VALIDATOR_WITHDRAWABILITY_DELAY
