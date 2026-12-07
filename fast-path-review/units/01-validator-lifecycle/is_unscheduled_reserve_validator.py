def is_unscheduled_reserve_validator(validator: Validator) -> bool:
    """
    Check if ``validator`` is in the reserve with no activation scheduled.
    """
    return (
        validator.activation_eligibility_epoch < FAR_FUTURE_EPOCH
        and validator.activation_epoch == FAR_FUTURE_EPOCH
        and validator.exit_epoch == FAR_FUTURE_EPOCH
    )
