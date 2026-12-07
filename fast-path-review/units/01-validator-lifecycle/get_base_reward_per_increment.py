def get_base_reward_per_increment(state: BeaconState) -> Gwei:
    return Gwei(
        EFFECTIVE_BALANCE_INCREMENT
        * BASE_REWARD_FACTOR
        # [Modified in PQ]
        // integer_squareroot(get_total_active_balance(state) + get_total_reserve_balance(state))
    )
