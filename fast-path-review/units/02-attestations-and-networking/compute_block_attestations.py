def compute_block_attestations(
    state: BeaconState,
    single_attestations: Sequence[SingleAttestation],
) -> Sequence[Attestation]:
    """
    Return the attestations that ``single_attestations`` make up, in order of
    the first single attestation with each data.
    """
    groups: dict[Root, dict[ValidatorIndex, SingleAttestation]] = {}
    signature_count = 0
    for single_attestation in single_attestations:
        if signature_count == MAX_ATTESTATION_SIGNATURES_PER_BLOCK:
            break
        data = single_attestation.data
        committee_index = single_attestation.committee_index
        attester_index = single_attestation.attester_index
        # Skip an attester that is not in its committee in ``state``, or whose
        # signature does not verify against its public key in ``state``, as
        # when its attestation was checked against another branch
        if committee_index >= get_committee_count_per_slot(state, compute_epoch_at_slot(data.slot)):
            continue
        if attester_index not in get_beacon_committee(state, data.slot, committee_index):
            continue
        domain = get_domain(state, DOMAIN_BEACON_ATTESTER, data.target.epoch)
        if not xmss_verify(
            get_validator_xmss_pubkey(state, attester_index),
            compute_signing_root(data, domain),
            single_attestation.signature,
        ):
            continue
        data_root = hash_tree_root(data)
        if data_root not in groups:
            if len(groups) == MAX_ATTESTATIONS_ELECTRA:
                continue
            groups[data_root] = {}
        group = groups[data_root]
        if attester_index not in group:
            group[attester_index] = single_attestation
            signature_count += 1

    attestations = []
    for group in groups.values():
        data = next(iter(group.values())).data
        committee_indices = sorted({single.committee_index for single in group.values()})
        aggregation_bits = [
            validator_index in group
            for committee_index in committee_indices
            for validator_index in get_beacon_committee(state, data.slot, committee_index)
        ]
        signature = b"".join(bytes(group[index].signature) for index in sorted(group))
        attestations.append(
            Attestation(
                aggregation_bits=AggregationBits(data=aggregation_bits),
                data=data,
                signature=XMSSSignatures(data=signature),
                committee_bits=CommitteeBits(
                    data=[index in committee_indices for index in range(MAX_COMMITTEES_PER_SLOT)]
                ),
            )
        )
    return attestations
