class BeaconBlockBody(ProgressiveContainer):
    ACTIVE_FIELDS = active_fields(width=14, gaps=(1, 6, 7, 8, 9, 11))

    # [Modified in PQ:EIP8530]
    randao_reveal: VRFProof
    graffiti: Bytes32
    proposer_slashings: ProposerSlashings
    attester_slashings: AttesterSlashings
    attestations: Attestations
    # [Modified in PQ:EIPXXXX]
    # Removed `voluntary_exits`
    # [Modified in PQ:EIP8530]
    # Removed `sync_aggregate`
    # [Modified in PQ:EIP8530]
    # Removed `bls_to_execution_changes`
    signed_execution_payload_bid: SignedExecutionPayloadBid
    # [Modified in PQ:EIP8530]
    # Removed `payload_attestations`
    parent_execution_requests: ExecutionRequests
    # [New in PQ:EIP8530]
    proof: AttestationProof
