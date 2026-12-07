def process_parent_execution_payload(state: BeaconState, block: BeaconBlock) -> None:
    bid = block.body.signed_execution_payload_bid.message
    parent_bid = state.latest_execution_payload_bid
    requests = block.body.parent_execution_requests

    if bid.parent_block_hash != parent_bid.block_hash:
        assert requests == ExecutionRequests.empty()
        return

    # [Modified in PQ:EIP8530]
    if compute_epoch_at_slot(parent_bid.slot) < PQ_FORK_EPOCH:
        # [New in PQ:EIP8205]
        assert len(requests.validator_preregistrations) == 0
        assert len(requests.builder_preregistrations) == 0
        # [New in PQ:EIPXXXX]
        assert len(requests.voluntary_exits) == 0
        # [Modified in PQ:EIP8530]
        requests_root = compute_pre_fork_execution_requests_root(requests)
    else:
        requests_root = hash_tree_root(requests)
    assert requests_root == parent_bid.execution_requests_root
    apply_parent_execution_payload(state, requests)
