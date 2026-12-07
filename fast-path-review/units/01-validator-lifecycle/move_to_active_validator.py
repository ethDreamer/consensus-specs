def move_to_active_validator(
    state: BeaconState, index: ValidatorIndex, effective_balance: Gwei
) -> None:
    """
    Schedule the activation of the validator at ``index``, booked on
    consolidation churn for ``effective_balance``.
    """
    validator = state.validators[index]
    if is_replaced_validator(validator):
        validator.activation_eligibility_epoch = PQ_FORK_EPOCH
    validator.activation_epoch = compute_consolidation_epoch_and_update_churn(
        state, effective_balance
    )
