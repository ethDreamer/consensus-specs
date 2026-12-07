def is_valid_indexed_attestation(
    state: BeaconState,
    indexed_attestation: IndexedAttestation,
) -> bool:
    """
    Check if ``indexed_attestation`` is not empty, has sorted and unique
    indices and has a valid stark proof.
    """
    indices = indexed_attestation.attesting_indices
    if (
        len(indices) == 0
        # [Modified in PQ:EIP8530]
        or len(indices) > MAX_VALIDATORS_PER_COMMITTEE * MAX_COMMITTEES_PER_SLOT_PQ
        or list(indices) != sorted(set(indices))
    ):
        return False
    pubkeys = [state.validators[index].pubkey for index in indices]
    domain = get_domain(state, DOMAIN_BEACON_ATTESTER, indexed_attestation.data.target.epoch)
    signing_root = compute_signing_root(indexed_attestation.data, domain)
    # [New in PQ:EIP8530]
    statement = XMSSAggregateStatement(pubkeys=pubkeys, message=signing_root)
    # [Modified in PQ:EIP8530]
    return stark_verify_aggregates([statement], indexed_attestation.proof)
