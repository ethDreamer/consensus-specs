def is_active_validator(validator: Validator, epoch: Epoch) -> bool:
    """
    Check if ``validator`` is active.
    """
    # [New in PQ]
    # A replaced validator leaves the active set when the validator replacing it
    # joins
    if is_replaced_validator(validator) and validator.activation_eligibility_epoch <= epoch:
        return False
    return validator.activation_epoch <= epoch < validator.exit_epoch
