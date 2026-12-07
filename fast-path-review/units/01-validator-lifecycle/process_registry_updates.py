def process_registry_updates(state: BeaconState) -> None:
    current_epoch = get_current_epoch(state)

    # Process activation eligibility and ejections
    for index, validator in enumerate(state.validators):
        if is_eligible_for_activation_queue(validator):
            validator.activation_eligibility_epoch = current_epoch + 1
        elif (
            is_active_validator(validator, current_epoch)
            and validator.effective_balance <= EJECTION_BALANCE
        ):
            initiate_validator_exit(state, ValidatorIndex(index))
        # [Modified in PQ]
        # Removed activations

    # [New in PQ]
    # Fill the seats that exits free from the registered validators of the reserve
    if get_consolidation_churn_limit(state) <= MIN_ACTIVATION_BALANCE:
        return
    seats_taken = len([
        validator for validator in state.validators if has_seat_validator(validator, current_epoch)
    ])
    if seats_taken >= MAX_ACTIVE_VALIDATORS:
        return
    open_seats = MAX_ACTIVE_VALIDATORS - seats_taken
    candidates = [
        ValidatorIndex(index)
        for index, validator in enumerate(state.validators)
        if is_refill_candidate(state, validator)
        and validator.effective_balance >= MIN_ACTIVATION_BALANCE
    ]
    candidates.sort(
        key=lambda index: (
            MAX_EFFECTIVE_BALANCE_ELECTRA - state.validators[index].effective_balance,
            index,
        )
    )
    for index in candidates[:open_seats]:
        move_to_active_validator(state, index, state.validators[index].effective_balance)
