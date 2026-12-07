def process_reserve_rewards(state: BeaconState) -> None:
    # No rewards are paid in the genesis epoch, as in `process_rewards_and_penalties`
    if get_current_epoch(state) == GENESIS_EPOCH:
        return
    if is_in_inactivity_leak(state):
        return
    previous_epoch = get_previous_epoch(state)
    active_increments = get_total_active_balance(state) // EFFECTIVE_BALANCE_INCREMENT
    participating_increments = [
        get_total_balance(
            state, get_unslashed_participating_indices(state, flag_index, previous_epoch)
        )
        // EFFECTIVE_BALANCE_INCREMENT
        for flag_index in range(len(PARTICIPATION_FLAG_WEIGHTS))
    ]
    for index in get_reserve_validator_indices(state, previous_epoch):
        # A replaced validator that is slashed is paid nothing
        if state.validators[index].slashed:
            continue
        base_reward = get_base_reward(state, index)
        reward = Gwei(0)
        for flag_index, weight in enumerate(PARTICIPATION_FLAG_WEIGHTS):
            reward_numerator = base_reward * weight * participating_increments[flag_index]
            reward += reward_numerator // (active_increments * WEIGHT_DENOMINATOR)
        increase_balance(state, index, reward - reward // RESERVE_REWARD_QUOTIENT)
