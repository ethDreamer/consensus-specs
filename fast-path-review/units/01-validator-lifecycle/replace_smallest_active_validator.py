def replace_smallest_active_validator(
    state: BeaconState, index: ValidatorIndex, effective_balance: Gwei
) -> bool:
    """
    Activate the validator at ``index`` in place of the smallest active
    validator if ``effective_balance`` is larger, and return whether it was.
    """
    if get_consolidation_churn_limit(state) <= MIN_ACTIVATION_BALANCE:
        return False
    smallest = get_smallest_active_validator_index(state)
    if smallest is None:
        return False
    if effective_balance <= state.validators[smallest].effective_balance:
        return False
    move_to_active_validator(state, index, effective_balance)
    # The smallest validator is replaced: it leaves the active set when the new
    # validator joins it
    validator = state.validators[index]
    state.validators[smallest].activation_eligibility_epoch = validator.activation_epoch
    return True
