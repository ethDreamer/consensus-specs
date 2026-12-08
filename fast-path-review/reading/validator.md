# validator.md — fast-path reading view

[Reading guide](README.md) · [Pinned fast original](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/validator.md) · [Pinned regular-PQ original](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/validator.md)

**Review guide — editorial, not specification text.** This is the operational reading path: duties must be recomputed at the fork; reserve/replaced validators behave differently; deposits compete for seats; and proposers pack single attestations directly. The **Attestations** section includes the actual grouping algorithm and the source's priority rules after missed slots.

Common VRF-tree construction, XMSS signing instructions, and shared sync-committee removal are omitted. Preregistration prose inside the deposit instructions is retained so the source's deposit workflow remains understandable.

> **Reading convention:** Below the divider, headings, prose, tables and code are source excerpts. “Review note” and “Source” annotations are editorial. Original `[New in PQ]` / `[Modified in PQ]` labels refer to the source’s parent fork, **not** necessarily to a difference from regular PQ. Shared sections are omitted, but shared context within a selected section is retained. Relative links point to pinned originals.

---

## Validator assignments

> **Review note:** These instructions cover cached duties at the fork and the operating obligations of reserve/replaced validators.

> **Source:** [fast spec, lines 160–176](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/validator.md#L160).

The upgrade changes the active set of the epoch before it and of the upgrade
epoch, after their seeds are fixed. A validator computes its attestation and
proposer duties for the upgrade epoch and the next from the upgraded state, not
from a Heze state, and a client does not reuse a shuffling or proposer lookahead
it cached for them before the upgrade. The PTC window is carried over.

A validator in the reserve has no duties. A registered one can be activated into
a seat that exits free at any finalized epoch, with no action of its own, so its
client should keep running and watch for its activation.

A replaced validator keeps its duties until the epoch at which it leaves the
active set, its `activation_eligibility_epoch`, and can still be slashed for
anything it signed while active, so its client should keep its slashing
protection until it has exited.

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/validator.md`, line 291](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/validator.md#L291)



</details>

## Depositing after the upgrade

> **Source:** [fast spec, lines 177–206](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/validator.md#L177).

*[New in PQ]*

A new validator deposits to the deposit contract with `XMSS_DEPOSIT_PREFIX`
followed by its XMSS public key as the public key, and its VRF root as the first
32 bytes of the signature, the rest of which is ignored. It enters only if its
key is not registered, its first deposit alone is at least
`MIN_ACTIVATION_BALANCE`, and its effective balance is larger than that of the
smallest active validator when the deposit is applied, while consolidations are
not stopped; otherwise the validator sweep refunds it and the key cannot be used
again. Its withdrawal credentials must have the `0x01` or `0x02` prefix, since a
deposit with `0x00` credentials for a new validator is dropped. The deposit is
not signed, so another deposit with the same public key that is applied first
creates the validator with its own withdrawal credentials. A depositor should
preregister its key, or otherwise send its deposit privately, so that it is not
copied first.

To protect its deposit, a new validator can first preregister, binding its XMSS
public key to its withdrawal credentials and VRF root. It signs the binding at a
new leaf and submits it with the signature to the system contract, which
verifies the signature and emits a `ValidatorPreregistrationRequest` without it.
The validator waits until its binding is in `state.validator_preregistrations`,
then submits its deposit before the binding's `expiry_epoch`. Until then, a
deposit for the key is discarded unless its withdrawal credentials and VRF root
match the binding. If the binding is not stored, the key may already be
registered or in a deposit, so the validator generates a new key and
preregisters that one instead. Anyone can resubmit an expired binding, so a
validator that wants different credentials or VRF root uses a new key.

> **Review note:** No uniquely matched section heading in the regular-PQ file; consult the pinned original for its differently organized material.

## Beacon chain responsibilities

### Block and sidecar proposal

#### Constructing the `BeaconBlockBody`

##### Attestations

> **Review note:** This section replaces the proposer’s proof/aggregate workflow with grouping and concatenating verified SingleAttestations. Keep the final priority rules in view when considering missed-slot recovery.

> **Source:** [fast spec, lines 260–356](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/validator.md#L260).

*[Modified in PQ]*

Attestations are not aggregated on the network. The proposer builds the block's
attestations from the `SingleAttestation`s it received on the attestation
subnets, one `Attestation` for each `AttestationData`, with a bit for each
attester in committee order and their signatures in the order of their indices.
It passes the single attestations that are valid for inclusion in the block, in
order of priority, to `compute_block_attestations`, which keeps the first single
attestation of each attester for each data, skips one whose committee index is
out of range, whose attester is not in its committee, or whose signature does
not verify in the block's pre-state, and stops at the per-block limits. Gossip
checked each signature against another state, which another branch can give
other committees or public keys. A node that verified the same signature for the
same public key and signing root need not verify it again.

```python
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
```

A block holds at most `MAX_ATTESTATIONS_ELECTRA` attestations, one per data, and
`MAX_ATTESTATION_SIGNATURES_PER_BLOCK` signatures. After missed slots, the
single attestations of several slots wait for one block and can exceed these
limits. A signature costs the same block space whatever it earns, so the
proposer orders the single attestations by the reward they bring:

1. Those of attesters that the chain does not yet credit for the data's target
   epoch with the flags the attestation would earn come first. Others earn
   nothing, and the proposer leaves them out.
2. Among those, the previous slot's come first, since only they earn the head
   flag, then those still timely for the source flag, then the rest, those with
   a target in the previous epoch first, since they all leave the includable
   range at the next epoch boundary.
3. Within a slot, data with more attesters comes first, so the attestation limit
   leaves out the fewest signatures.

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/validator.md`, line 384](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/validator.md#L384)

*[Modified in PQ:EIP8530]*

The proposer should run the following function to construct an on chain final
aggregate from a list of network aggregates with equal `AttestationData`:

```python
def compute_on_chain_aggregate(network_aggregates: Sequence[Attestation]) -> Attestation:
    aggregates = sorted(
        network_aggregates, key=lambda a: get_committee_indices(a.committee_bits)[0]
    )

    data = aggregates[0].data
    aggregation_bits = AggregationBits()
    for a in aggregates:
        for b in a.aggregation_bits:
            aggregation_bits.append(b)

    committee_indices = [
        get_committee_indices(aggregate.committee_bits)[0] for aggregate in aggregates
    ]
    # [Modified in PQ:EIP8530]
    committee_flags = [(index in committee_indices) for index in range(MAX_COMMITTEES_PER_SLOT_PQ)]
    committee_bits = CommitteeBits(data=committee_flags)

    return Attestation(
        aggregation_bits=AggregationBits(data=aggregation_bits),
        data=data,
        # [Modified in PQ:EIP8530]
        # Removed `signature`
        committee_bits=CommitteeBits(data=committee_bits),
    )
```

</details>

##### Execution requests

> **Source:** [fast spec, lines 386–473](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/validator.md#L386).

*[Modified in PQ]*

*Note*: The function `get_execution_requests` is modified to parse the voluntary
exit and validator preregistration requests.

```python
def get_execution_requests(execution_requests_list: Sequence[bytes]) -> ExecutionRequests:
    deposits = DepositRequests()
    withdrawals = WithdrawalRequests()
    consolidations = ConsolidationRequests()
    builder_deposits = BuilderDepositRequests()
    builder_exits = BuilderExitRequests()
    validator_pq_registrations = ValidatorPQRegistrationRequests()
    builder_pq_registrations = BuilderPQRegistrationRequests()
    # [New in PQ]
    voluntary_exits = VoluntaryExitRequests()
    # [New in PQ:EIP8205]
    validator_preregistrations = ValidatorPreregistrationRequests()

    request_types = [
        DEPOSIT_REQUEST_TYPE,
        WITHDRAWAL_REQUEST_TYPE,
        CONSOLIDATION_REQUEST_TYPE,
        BUILDER_DEPOSIT_REQUEST_TYPE,
        BUILDER_EXIT_REQUEST_TYPE,
        VALIDATOR_PQ_REGISTRATION_REQUEST_TYPE,
        BUILDER_PQ_REGISTRATION_REQUEST_TYPE,
        # [New in PQ:EIP8205]
        VALIDATOR_PREREGISTRATION_REQUEST_TYPE,
        # [New in PQ]
        VOLUNTARY_EXIT_REQUEST_TYPE,
    ]

    prev_request_type = None
    for request in execution_requests_list:
        request_type, request_data = request[0:1], request[1:]

        # Check that the request type is valid
        assert request_type in request_types
        # Check that the request data is not empty
        assert len(request_data) != 0
        # Check that requests are in strictly ascending order
        # Each successive type must be greater than the last with no duplicates
        assert prev_request_type is None or prev_request_type < request_type
        prev_request_type = request_type

        if request_type == DEPOSIT_REQUEST_TYPE:
            deposits = ssz_deserialize(DepositRequests, request_data)
        elif request_type == WITHDRAWAL_REQUEST_TYPE:
            withdrawals = ssz_deserialize(WithdrawalRequests, request_data)
        elif request_type == CONSOLIDATION_REQUEST_TYPE:
            consolidations = ssz_deserialize(ConsolidationRequests, request_data)
        elif request_type == BUILDER_DEPOSIT_REQUEST_TYPE:
            builder_deposits = ssz_deserialize(BuilderDepositRequests, request_data)
        elif request_type == BUILDER_EXIT_REQUEST_TYPE:
            builder_exits = ssz_deserialize(BuilderExitRequests, request_data)
        elif request_type == VALIDATOR_PQ_REGISTRATION_REQUEST_TYPE:
            validator_pq_registrations = ssz_deserialize(
                ValidatorPQRegistrationRequests, request_data
            )
        elif request_type == BUILDER_PQ_REGISTRATION_REQUEST_TYPE:
            builder_pq_registrations = ssz_deserialize(BuilderPQRegistrationRequests, request_data)
        # [New in PQ:EIP8205]
        elif request_type == VALIDATOR_PREREGISTRATION_REQUEST_TYPE:
            validator_preregistrations = ssz_deserialize(
                ValidatorPreregistrationRequests, request_data
            )
        # [New in PQ]
        elif request_type == VOLUNTARY_EXIT_REQUEST_TYPE:
            voluntary_exits = ssz_deserialize(VoluntaryExitRequests, request_data)

    return ExecutionRequests(
        deposits=deposits,
        withdrawals=withdrawals,
        consolidations=consolidations,
        builder_deposits=builder_deposits,
        builder_exits=builder_exits,
        validator_pq_registrations=validator_pq_registrations,
        builder_pq_registrations=builder_pq_registrations,
        # [New in PQ]
        voluntary_exits=voluntary_exits,
        # [New in PQ:EIP8205]
        validator_preregistrations=validator_preregistrations,
    )
```

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/validator.md`, line 478](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/validator.md#L478)

*[Modified in PQ:EIP8205:EIPXXXX]*

*Note*: The function `get_execution_requests` is modified to parse validator
preregistration, builder preregistration, and voluntary exit requests.

```python
def get_execution_requests(execution_requests_list: Sequence[bytes]) -> ExecutionRequests:
    deposits = DepositRequests()
    withdrawals = WithdrawalRequests()
    consolidations = ConsolidationRequests()
    builder_deposits = BuilderDepositRequests()
    builder_exits = BuilderExitRequests()
    validator_pq_registrations = ValidatorPQRegistrationRequests()
    builder_pq_registrations = BuilderPQRegistrationRequests()
    # [New in PQ:EIP8205]
    validator_preregistrations = ValidatorPreregistrationRequests()
    # [New in PQ:EIP8205]
    builder_preregistrations = BuilderPreregistrationRequests()
    # [New in PQ:EIPXXXX]
    voluntary_exits = VoluntaryExitRequests()

    request_types = [
        DEPOSIT_REQUEST_TYPE,
        WITHDRAWAL_REQUEST_TYPE,
        CONSOLIDATION_REQUEST_TYPE,
        BUILDER_DEPOSIT_REQUEST_TYPE,
        BUILDER_EXIT_REQUEST_TYPE,
        VALIDATOR_PQ_REGISTRATION_REQUEST_TYPE,
        BUILDER_PQ_REGISTRATION_REQUEST_TYPE,
        # [New in PQ:EIP8205]
        VALIDATOR_PREREGISTRATION_REQUEST_TYPE,
        # [New in PQ:EIP8205]
        BUILDER_PREREGISTRATION_REQUEST_TYPE,
        # [New in PQ:EIPXXXX]
        VOLUNTARY_EXIT_REQUEST_TYPE,
    ]

    prev_request_type = None
    for request in execution_requests_list:
        request_type, request_data = request[0:1], request[1:]

        assert request_type in request_types
        assert len(request_data) != 0
        assert prev_request_type is None or prev_request_type < request_type
        prev_request_type = request_type

        if request_type == DEPOSIT_REQUEST_TYPE:
            deposits = ssz_deserialize(DepositRequests, request_data)
        elif request_type == WITHDRAWAL_REQUEST_TYPE:
            withdrawals = ssz_deserialize(WithdrawalRequests, request_data)
        elif request_type == CONSOLIDATION_REQUEST_TYPE:
            consolidations = ssz_deserialize(ConsolidationRequests, request_data)
        elif request_type == BUILDER_DEPOSIT_REQUEST_TYPE:
            builder_deposits = ssz_deserialize(BuilderDepositRequests, request_data)
        elif request_type == BUILDER_EXIT_REQUEST_TYPE:
            builder_exits = ssz_deserialize(BuilderExitRequests, request_data)
        elif request_type == VALIDATOR_PQ_REGISTRATION_REQUEST_TYPE:
            validator_pq_registrations = ssz_deserialize(
                ValidatorPQRegistrationRequests, request_data
            )
        elif request_type == BUILDER_PQ_REGISTRATION_REQUEST_TYPE:
            builder_pq_registrations = ssz_deserialize(BuilderPQRegistrationRequests, request_data)
        # [New in PQ:EIP8205]
        elif request_type == VALIDATOR_PREREGISTRATION_REQUEST_TYPE:
            validator_preregistrations = ssz_deserialize(
                ValidatorPreregistrationRequests, request_data
            )
        # [New in PQ:EIP8205]
        elif request_type == BUILDER_PREREGISTRATION_REQUEST_TYPE:
            builder_preregistrations = ssz_deserialize(BuilderPreregistrationRequests, request_data)
        # [New in PQ:EIPXXXX]
        elif request_type == VOLUNTARY_EXIT_REQUEST_TYPE:
            voluntary_exits = ssz_deserialize(VoluntaryExitRequests, request_data)

    return ExecutionRequests(
        deposits=deposits,
        withdrawals=withdrawals,
        consolidations=consolidations,
        builder_deposits=builder_deposits,
        builder_exits=builder_exits,
        validator_pq_registrations=validator_pq_registrations,
        builder_pq_registrations=builder_pq_registrations,
        # [New in PQ:EIP8205]
        validator_preregistrations=validator_preregistrations,
        # [New in PQ:EIP8205]
        builder_preregistrations=builder_preregistrations,
        # [New in PQ:EIPXXXX]
        voluntary_exits=voluntary_exits,
    )
```

</details>

### Attestation aggregation

> **Review note:** This is the explicit removal of the validator aggregator role.

> **Source:** [fast spec, lines 537–543](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/validator.md#L537).

*[Modified in PQ]*

Attestations are not aggregated. A validator is never an aggregator, and sends
no `SignedAggregateAndProof`.

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/validator.md`, line 656](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/validator.md#L656)



</details>

---

**Scope of this reading view — editorial.** Unselected sections are omitted, including common machinery and some representation/integration changes. This is not an exhaustive semantic diff or an amended normative spec. The pinned originals remain authoritative.

<details>
<summary>Sections omitted from this file</summary>

- Introduction
- Constants
- Misc
- Becoming a validator
- Initialization
- VRF tree
- New `compute_vrf_secret`
- New `compute_vrf_node`
- New `compute_vrf_root`
- New `compute_vrf_proof`
- XMSS public key
- Broadcasting `SignedProposerPreferences`
- Randao reveal
- Voluntary exits
- Sync committee
- BLS to execution changes
- Payload attestations
- Packaging into a `SignedBeaconBlock`
- State root
- Signature
- Attesting
- Construct attestation
- Signature
- Sync committees
- Payload timeliness attestation
- Constructing the `PayloadAttestationMessage`
- Protection best practices

</details>
