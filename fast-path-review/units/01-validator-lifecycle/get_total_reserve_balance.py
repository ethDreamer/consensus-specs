def get_total_reserve_balance(state: BeaconState) -> Gwei:
    """
    Return the combined effective balance of the validators in the reserve
    at the current epoch.
    """
    return Gwei(
        sum(
            state.validators[index].effective_balance
            for index in get_reserve_validator_indices(state, get_current_epoch(state))
        )
    )
