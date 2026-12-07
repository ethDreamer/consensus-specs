def is_refill_candidate(state: BeaconState, validator: Validator) -> bool:
    """
    Check if ``validator`` can fill a seat that exits free.
    """
    # A validator that is exiting cannot
    if validator.exit_epoch != FAR_FUTURE_EPOCH:
        return False
    # A replaced validator, once it has left the active set
    if is_replaced_validator(validator):
        return validator.activation_eligibility_epoch < get_current_epoch(state)
    # A registered validator in the reserve, once the upgrade epoch is finalized
    return (
        is_eligible_for_activation(state, validator)
        and validator.activation_eligibility_epoch == PQ_FORK_EPOCH
    )
