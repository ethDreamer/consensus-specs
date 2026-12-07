def process_parent_execution_payload(state: BeaconState, block: BeaconBlock) -> None:
    bid = block.body.signed_execution_payload_bid.message
    parent_bid = state.latest_execution_payload_bid
    requests = block.body.parent_execution_requests

    if bid.parent_block_hash != parent_bid.block_hash:
        # Parent was EMPTY -- no execution requests expected
        assert requests == ExecutionRequests.empty()
        return

    # [Modified in PQ]
    if compute_epoch_at_slot(parent_bid.slot) < PQ_FORK_EPOCH:
        # Parent was FULL before the upgrade -- its bid commits to the Heze type
        assert len(requests.voluntary_exits) == 0
        # [New in PQ:EIP8205]
        assert len(requests.validator_preregistrations) == 0
        requests_root = hash_tree_root(
            heze.ExecutionRequests(
                deposits=requests.deposits,
                withdrawals=requests.withdrawals,
                consolidations=requests.consolidations,
                builder_deposits=requests.builder_deposits,
                builder_exits=requests.builder_exits,
                validator_pq_registrations=requests.validator_pq_registrations,
                builder_pq_registrations=requests.builder_pq_registrations,
            )
        )
    else:
        requests_root = hash_tree_root(requests)
    # Parent was FULL -- verify the bid commitment and apply the payload
    assert requests_root == parent_bid.execution_requests_root
    apply_parent_execution_payload(state, requests)
