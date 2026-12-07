def validate_attester_slashing_gossip(
    seen: Seen,
    store: Store,
    attester_slashing: AttesterSlashing,
) -> None:
    """
    Validate an AttesterSlashing for gossip propagation.
    Raises GossipIgnore or GossipReject on validation failure.
    """
    attestation_1 = attester_slashing.attestation_1
    attestation_2 = attester_slashing.attestation_2

    attesting_indices_1 = set(attestation_1.attesting_indices)
    attesting_indices_2 = set(attestation_2.attesting_indices)
    slashable_indices = attesting_indices_1.intersection(attesting_indices_2)

    # [IGNORE] At least one index in the intersection has not yet been seen
    new_indices = slashable_indices.difference(seen.attester_slashing_indices)
    if len(new_indices) == 0:
        raise GossipIgnore("all attester slashing indices already seen")

    # [REJECT] The attestation data is slashable (double vote or surround vote)
    if not is_slashable_attestation_data(attestation_1.data, attestation_2.data):
        raise GossipReject("attestation data is not slashable")

    state = store.block_states[get_head(store).root]

    # [REJECT] All validator indices in the first indexed attestation are valid
    if any(index >= len(state.validators) for index in attestation_1.attesting_indices):
        raise GossipReject("validator index out of range in indexed attestation 1")

    # [REJECT] All validator indices in the second indexed attestation are valid
    if any(index >= len(state.validators) for index in attestation_2.attesting_indices):
        raise GossipReject("validator index out of range in indexed attestation 2")

    for number, indexed_attestation in enumerate((attestation_1, attestation_2), start=1):
        indices = indexed_attestation.attesting_indices

        # [New in PQ:EIP8530]
        # [REJECT] The indexed attestation has at least one index
        if len(indices) == 0:
            raise GossipReject(f"indexed attestation {number} has no indices")

        # [New in PQ:EIP8530]
        # [REJECT] The indexed attestation does not exceed the maximum number of indices
        if len(indices) > MAX_VALIDATORS_PER_COMMITTEE * MAX_COMMITTEES_PER_SLOT_PQ:
            raise GossipReject(f"indexed attestation {number} has too many indices")

        # [New in PQ:EIP8530]
        # [REJECT] The indexed attestation indices are sorted and unique
        if list(indices) != sorted(set(indices)):
            raise GossipReject(f"indexed attestation {number} indices are not sorted and unique")

    # [Modified in PQ:EIP8530]
    # [REJECT] At least one validator in the intersection is slashable
    current_epoch = get_current_epoch(state)
    validators = [state.validators[index] for index in slashable_indices]
    if not any(is_slashable_validator(validator, current_epoch) for validator in validators):
        raise GossipReject("no slashable validators in intersection")

    for number, indexed_attestation in enumerate((attestation_1, attestation_2), start=1):
        # [New in PQ:EIP8530]
        # [REJECT] The indexed attestation stark is valid
        indices = indexed_attestation.attesting_indices
        pubkeys = [state.validators[index].pubkey for index in indices]
        domain = get_domain(state, DOMAIN_BEACON_ATTESTER, indexed_attestation.data.target.epoch)
        signing_root = compute_signing_root(indexed_attestation.data, domain)
        statement = XMSSAggregateStatement(pubkeys=pubkeys, message=signing_root)
        if not stark_verify_aggregates([statement], indexed_attestation.proof):
            raise GossipReject(f"invalid indexed attestation {number} stark")

    seen.attester_slashing_indices.update(slashable_indices)
