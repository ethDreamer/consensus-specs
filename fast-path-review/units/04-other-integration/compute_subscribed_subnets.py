def compute_subscribed_subnets(node_id: NodeID, epoch: Epoch) -> Sequence[SubnetID]:
    # [Modified in PQ:EIP8530]
    return [
        compute_subscribed_subnet(node_id, epoch, index) for index in range(SUBNETS_PER_NODE_PQ)
    ]
