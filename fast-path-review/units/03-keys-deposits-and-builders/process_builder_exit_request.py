def process_builder_exit_request(state: BeaconState, request: BuilderExitRequest) -> None:
    # [New in PQ:EIP8530]
    pubkey = XMSSPubkey(request.pubkey[16:])
    builder_pubkeys = [builder.pubkey for builder in state.builders]
    # [Modified in PQ:EIP8530]
    if pubkey not in builder_pubkeys:
        return

    # [Modified in PQ:EIP8530]
    builder_index = BuilderIndex(builder_pubkeys.index(pubkey))
    builder = state.builders[builder_index]

    if not is_active_builder(state, builder_index):
        return
    if builder.execution_address != request.source_address:
        return
    if get_pending_balance_to_withdraw_for_builder(state, builder_index) != 0:
        return

    initiate_builder_exit(state, builder_index)
