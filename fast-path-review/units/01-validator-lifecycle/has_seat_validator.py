def has_seat_validator(validator: Validator, epoch: Epoch) -> bool:
    """
    Check if ``validator`` holds a seat in the active set at ``epoch``.
    """
    # A validator that has exited holds no seat, including one that the upgrade
    # exited while it was scheduled to be activated
    if validator.exit_epoch <= epoch:
        return False
    # A replaced validator gives its seat to the validator replacing it
    if is_replaced_validator(validator):
        return False
    # An active validator, or one scheduled to fill a seat, holds one
    return validator.activation_epoch != FAR_FUTURE_EPOCH
