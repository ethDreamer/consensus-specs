def get_smallest_active_validator_index(state: BeaconState) -> ValidatorIndex | None:
    """
    Return the index of the active validator that a new validator replaces.
    """
    current_epoch = get_current_epoch(state)
    replaceable_indices = [
        ValidatorIndex(index)
        for index, validator in enumerate(state.validators)
        if is_active_validator(validator, current_epoch)
        and validator.exit_epoch == FAR_FUTURE_EPOCH
        and not is_replaced_validator(validator)
    ]
    if len(replaceable_indices) == 0:
        return None
    return min(
        replaceable_indices,
        key=lambda i: (state.validators[i].effective_balance, len(state.validators) - i),
    )
