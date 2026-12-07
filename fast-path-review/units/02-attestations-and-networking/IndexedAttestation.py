class IndexedAttestation(ProgressiveContainer):
    ACTIVE_FIELDS = active_fields(width=4, gaps=(2,))

    attesting_indices: AttestingIndices
    data: AttestationData
    # [Modified in PQ:EIP8530]
    # Removed `signature`
    # [New in PQ:EIP8530]
    proof: AttestationProof
