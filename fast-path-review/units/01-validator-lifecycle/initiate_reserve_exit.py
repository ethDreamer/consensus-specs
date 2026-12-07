def initiate_reserve_exit(state: BeaconState, index: ValidatorIndex) -> bool:
    """
    Exit the validator at ``index`` at the next epoch if it is in the reserve
    with no activation scheduled, and return whether it was.
    """
    validator = state.validators[index]
    current_epoch = get_current_epoch(state)
    if not is_reserve_validator(validator, current_epoch):
        return False
    if has_seat_validator(validator, current_epoch):
        return False
    # [New in PQ]
    # A replaced validator can still be slashed, so it exits as an active
    # validator does
    if is_replaced_validator(validator):
        return False
    validator.exit_epoch = current_epoch + 1
    validator.withdrawable_epoch = current_epoch + 1
    return True
