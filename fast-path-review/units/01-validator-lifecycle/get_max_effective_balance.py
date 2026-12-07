def get_max_effective_balance(validator: Validator) -> Gwei:
    """
    Get max effective balance for ``validator``.
    """
    # [New in PQ]
    if is_unscheduled_reserve_validator(validator):
        return validator.effective_balance
    # [New in PQ]
    if is_replaced_validator(validator) and validator.exit_epoch == FAR_FUTURE_EPOCH:
        return validator.effective_balance
    if has_compounding_withdrawal_credential(validator):
        return MAX_EFFECTIVE_BALANCE_ELECTRA
    else:
        return MIN_ACTIVATION_BALANCE
