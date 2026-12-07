def process_preregistration_expiry(state: BeaconState) -> None:
    """
    Remove the validator preregistrations that have expired.
    """
    latest_payload_epoch = compute_epoch_at_slot(state.latest_execution_payload_bid.slot)
    state.validator_preregistrations = ValidatorPreregistrations(
        data=[
            preregistration
            for preregistration in state.validator_preregistrations
            if latest_payload_epoch < preregistration.expiry_epoch
        ]
    )
