def is_reserve_validator(validator: Validator, epoch: Epoch) -> bool:
    """
    Check if ``validator`` is in the reserve at ``epoch``.
    """
    # A replaced validator is in the reserve from when it leaves the active set
    # until its exit epoch
    if is_replaced_validator(validator):
        return validator.activation_eligibility_epoch <= epoch < validator.exit_epoch
    # An activated validator is not in the reserve
    if validator.activation_epoch <= epoch:
        return False
    # A validator scheduled to enter by a deposit, whose eligibility epoch is
    # after the upgrade, is not in the reserve before its activation epoch
    if (
        has_seat_validator(validator, epoch)
        and validator.activation_eligibility_epoch > PQ_FORK_EPOCH
    ):
        return False
    # A validator not yet active, moved to the reserve at the upgrade or
    # scheduled to fill a seat by refill: in the reserve while not exiting,
    # and after a full exit request until its exit epoch, which is also its
    # withdrawable epoch
    return epoch < validator.exit_epoch == validator.withdrawable_epoch
