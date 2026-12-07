def process_deposit_request(state: BeaconState, deposit_request: DepositRequest) -> None:
    # [New in PQ:EIP8205]
    if deposit_request.pubkey[:16] == XMSS_DEPOSIT_PREFIX:
        pubkey = XMSSPubkey(deposit_request.pubkey[16:])
        preregistration = get_validator_preregistration(state, pubkey)
        if preregistration is not None:
            if deposit_request.withdrawal_credentials != preregistration.withdrawal_credentials:
                return
            if Root(deposit_request.signature[:32]) != preregistration.vrf_root:
                return
            remove_validator_preregistration(state, pubkey)

    state.pending_deposits.append(
        PendingDeposit(
            pubkey=deposit_request.pubkey,
            withdrawal_credentials=deposit_request.withdrawal_credentials,
            amount=deposit_request.amount,
            signature=deposit_request.signature,
            slot=state.slot,
        )
    )
