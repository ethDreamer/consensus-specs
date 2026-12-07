def is_replaced_validator(validator: Validator) -> bool:
    """
    Check if ``validator`` is replaced, or is being replaced.
    """
    return validator.activation_epoch < validator.activation_eligibility_epoch
