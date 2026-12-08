# beacon-chain.md — fast-path reading view

[Reading guide](README.md) · [Pinned fast original](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md) · [Pinned regular-PQ original](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/beacon-chain.md)

**Review guide — editorial, not specification text.** This is the fast path's state-transition machinery. Read the source **Introduction** and **Active set** table, then the predicates defining reserve/replaced/seated validators. The mutators and epoch-processing sections show how seats are replaced/refilled and how reserve rewards work. The deposit and withdrawal sections complete that lifecycle.

The attestation sections show the other major difference: individual XMSS signatures are concatenated, and the block has a total signature budget including attester slashings. A changed container is shown in full to preserve its context; it does not mean every field is unique to the fast path. Common XMSS/VRF definitions and most key-lookup plumbing are omitted from this reading path.

> **Reading convention:** Below the divider, headings, prose, tables and code are source excerpts. “Review note” and “Source” annotations are editorial. Original `[New in PQ]` / `[Modified in PQ]` labels refer to the source’s parent fork, **not** necessarily to a difference from regular PQ. Shared sections are omitted, but shared context within a selected section is retained. Relative links point to pinned originals.

---

## Introduction

> **Review note:** Shared introductory paragraphs on keys, RANDAO, exits and removed BLS features are omitted here. The four source topic paragraphs below are unchanged.

> **Source:** [fast spec, lines 115–209](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L115).

**Attestations.** XMSS has no aggregation. An attestation instead carries the
XMSS signatures of its attesters concatenated, in the order of their validator
indices, as in an indexed attestation. A block carries at most
`MAX_ATTESTATION_SIGNATURES_PER_BLOCK` attestation signatures, counting those of
its attester slashings. There are no aggregators: the proposer builds the
attestations of its block from the single attestations it receives.

**Active set.** The active set is capped at `MAX_ACTIVE_VALIDATORS`, which
bounds the signatures a slot needs. At the upgrade, the registered validators
with the largest effective balances stay active, up to the cap. Every other
validator that stays joins the reserve: a registered validator beyond the cap or
not yet active, and a validator that did not register but was active and not
exiting, with an execution withdrawal address. The upgrade makes it not yet
active, as a validator waiting for activation is. So it keeps its balance, has
no duties, cannot be slashed and counts in no total of active stake. When exits
free seats in the active set, they go to the registered validators in the
reserve, largest effective balance first, at the pace of consolidation churn.
Other validators enter only by deposit, as described below. A validator in the
reserve is paid the attestation reward of an active validator that attested,
less `1 / RESERVE_REWARD_QUOTIENT` of it, and base rewards follow the curve over
the active set and the reserve together. It stays in the reserve until its
withdrawal address asks for a full exit, which makes it leave the reserve and
become withdrawable at the next epoch, or a later upgrade changes it.

**Deposits.** Deposits continue, but a new validator enters only by replacing
the smallest active validator, which joins the reserve. As in EIP-8530, a
deposit for a new validator names `XMSS_DEPOSIT_PREFIX` followed by its XMSS
public key, and the first 32 bytes of its signature field are its VRF root. When
the deposit is applied, the new validator takes a seat if its key is not already
registered, it holds at least `MIN_ACTIVATION_BALANCE`, its effective balance is
larger than that of the smallest active validator that is neither exiting nor
replaced, and consolidations are not stopped. It is booked on consolidation
churn for its whole effective balance, and the replaced validator leaves the
active set at the epoch the new validator joins it. Otherwise the new validator
is exited at once, so that the validator sweep refunds it, as is a new validator
named by a BLS public key. A top-up is credited. A top-up to a refill candidate
makes it enter in the same way when its effective balance would be larger;
otherwise the effective balance of a validator in the reserve with no activation
scheduled, or of a replaced validator, does not grow, so the sweep withdraws the
top-up. A replaced validator stays slashable, can exit as an active validator
does, and returns through the refill once it has left. A deposit carries no
signature, so anyone who sees a deposit for a new XMSS public key can get a
deposit for the same key with its own withdrawal credentials applied first; the
later deposit then tops up that validator. As in EIP-8530, only a
preregistration, described below, protects against this, so a deposit made
without one stays exposed. Builder deposits continue as before. A builder
created after the upgrade has no XMSS key, so it cannot bid; its builder exit
request still withdraws it.

**Preregistrations.** As in EIP-8205, the holder of a key can first bind the key
to its withdrawal credentials and VRF root, with a preregistration signed by the
key. The system contract verifies the signature, so the preregistration request
it emits carries none. While the binding is active, a deposit for the key is
discarded unless it matches the binding, and the deposit that matches consumes
it. Builders do not preregister, since a builder created after the upgrade
cannot bid.

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/beacon-chain.md`, line 159](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/beacon-chain.md#L159)

This upgrade replaces the BLS signatures used by validators and builders with
leanXMSS, a hash-based signature scheme believed to be secure against a quantum
adversary.

This upgrade is meant as an emergency fork for when elliptic curve cryptography
can no longer be trusted, so it keeps only what consensus needs. It removes sync
committees, whose hundreds of signatures per slot serve only light clients, and
with them the light client protocol.

XMSS is a stateful scheme. A key covers a fixed number of one-time leaves, and
signing two different messages at the same leaf breaks the key. Each signature
carries its leaf index, and verification accepts a signature at any leaf. An
honest signer picks its leaves so that it never reuses one, see the
[honest validator guide](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/validator.md#protection-best-practices).

XMSS has no native aggregation. A STARK instead proves many XMSS signatures at
once, such as those of attestations in an `AttestationProof`.

XMSS signatures are not unique, so a proposer could grind a signature-based
RANDAO reveal. Each validator instead has a secret random value for each slot,
and registers as its VRF root the root of a Merkle tree whose leaf for a slot
commits to the slot's secret. Its RANDAO reveal is the secret for the slot with
the leaf's Merkle branch, a `VRFProof`, which the proposer committed to before
the fork. The branch holds only commitments, so it reveals no other secret.

Aggregators no longer select themselves. Each beacon committee has an
aggregation committee, sampled by effective balance and kept in
`aggregation_committee_window`.

A validator's record carries the XMSS public key and VRF root it registered
before the fork in place of its BLS public key, and a builder's record the XMSS
public key it registered. Validators that did not register are exited at the
fork and become withdrawable `UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY`
epochs later, and builders that did not register are withdrawn at the fork. See
[the fork document](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/fork.md) for details.

Execution layer requests keep their formats. A request's 48-byte public key
field is 16 zero bytes followed by an XMSS public key. Deposits no longer carry
a signature. Instead, the first 32 bytes of a deposit's 96-byte signature field
are the VRF root of the validator it creates. A legacy request made before the
fork names a BLS public key instead, whose first byte always has its top bit
set. A legacy deposit's validator takes the XMSS public key and VRF root that a
validator that did not register takes at the fork, and it is exited at once, so
the validator sweep refunds its balance after the withdrawability delay. A
legacy builder deposit's builder is keyed the same way and initiates its exit at
once. A legacy withdrawal or consolidation request is ignored.

Without deposit signatures, anyone who sees the first deposit for a new XMSS
public key could get in first with a deposit of their own withdrawal
credentials. As in [EIP-8205](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/eip8205/beacon-chain.md), the holder of a key
can first bind the key to its withdrawal credentials, and for a validator its
VRF root, with a preregistration signed by the key. Validators and builders
preregister separately, each with a request type of its own. The system contract
verifies the signature, so the preregistration request it emits carries none.
While the binding is active, a deposit of the same kind for the key is discarded
unless it matches the binding.

Voluntary exits are execution layer requests. A validator signs its exit, and
the system contract verifies the signature, so the voluntary exit request it
emits carries none. Anyone can submit a signed exit, not only the validator's
withdrawal address. The block body no longer has `voluntary_exits`.

`BLSToExecutionChange` is disabled, because its BLS signature could be forged.

Blocks no longer carry payload attestations, which spares proposers from
aggregating them. The payload timeliness committee still broadcasts its votes,
which fork choice uses as before.

Attestations no longer carry a signature. A block instead carries one `proof` of
the signatures of all its attestations, which replaces verifying each
attestation's aggregate signature in turn. An aggregate on the wire carries a
`proof` of its own in `AggregateAndProof`, and the proposer merges those into
the block's `proof`. A block includes attestations from at least
`MIN_ATTESTATION_INCLUSION_DELAY_PQ` slots before it, which gives the proposer
an extra slot to receive aggregates and merge their proofs.

*Note*: This specification is built upon [Heze](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/heze/beacon-chain.md).

</details>

## Types

### New `XMSSSignatures`

> **Source:** [fast spec, lines 236–248](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L236).

*[New in PQ]*

```python
class XMSSSignatures(ByteList):
    """
    The XMSS signatures of the participants of an attestation, concatenated.
    """

    LIMIT = MAX_VALIDATORS_PER_COMMITTEE * MAX_COMMITTEES_PER_SLOT * XMSS_SIGNATURE_SIZE
```

> **Review note:** No same-named effective unit appears in the regular-PQ comparison for `XMSSSignatures`. This does not rule out differently named machinery serving a related purpose.

## Presets

### Misc

> **Review note:** At these pinned tips, the fast mainnet preset has PTC_SIZE_PQ=128 while regular PQ has 32. This is a source difference, not the 32-member scenario used in the earlier bandwidth projection.

> **Source:** [fast spec, lines 357–364](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L357).

*[New in PQ]*

| Name          | Value                  |
| ------------- | ---------------------- |
| `PTC_SIZE_PQ` | `Uint64(2**7)` (= 128) |

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/beacon-chain.md`, line 476](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/beacon-chain.md#L476)

*[New in PQ:EIP8530]*

| Name                         | Value                 |
| ---------------------------- | --------------------- |
| `MAX_COMMITTEES_PER_SLOT_PQ` | `Uint64(2**4)` (= 16) |
| `PTC_SIZE_PQ`                | `Uint64(2**5)` (= 32) |

</details>

### Max operations per block

> **Review note:** This is a total signature budget, including attester slashings; it is not a one-attestation-container limit.

> **Source:** [fast spec, lines 365–379](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L365).

*[New in PQ]*

| Name                                   | Value                     |
| -------------------------------------- | ------------------------- |
| `MAX_ATTESTATION_SIGNATURES_PER_BLOCK` | `Uint64(2**10)` (= 1,024) |

*Note*: `MAX_ATTESTATION_SIGNATURES_PER_BLOCK` is two slots of a full active
set, `2 * MAX_ACTIVE_VALIDATORS // SLOTS_PER_EPOCH` on mainnet, so a block after
a missed slot carries both slots' attestations. It bounds the attestation
signatures of a block, those of attester slashings included, to about 2.35 MiB,
however votes split across heads. `MAX_ATTESTATIONS_ELECTRA` attestations leave
room for several distinct votes per slot in such a block.

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/beacon-chain.md`, line 505](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/beacon-chain.md#L505)

*[New in PQ:EIP8530]*

| Name                  | Value                 |
| --------------------- | --------------------- |
| `MAX_ATTESTATIONS_PQ` | `Uint64(2**4)` (= 16) |

</details>

## Configs

### Active set

> **Review note:** These are fast-path-specific cap and reserve-reward parameters. They are absent from the regular PQ config.

> **Source:** [fast spec, lines 406–418](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L406).

*[New in PQ]*

| Name                      | Value                      |
| ------------------------- | -------------------------- |
| `MAX_ACTIVE_VALIDATORS`   | `Uint64(2**14)` (= 16,384) |
| `RESERVE_REWARD_QUOTIENT` | `Uint64(10)`               |

*Note*: A validator in the reserve earns the attestation reward of an active
validator that attested, less `1 / RESERVE_REWARD_QUOTIENT` of it, 9/10 of it
with 10. Being active adds the rest, proposer rewards and execution layer fees.

> **Review note:** No uniquely matched section heading in the regular-PQ file; consult the pinned original for its differently organized material.

## Containers

### Modified containers

#### `Attestation`

> **Source:** [fast spec, lines 423–442](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L423).

*[Modified in PQ]*

*Note*: `signature` holds one XMSS signature for each attester, in the order of
their validator indices, so that `get_indexed_attestation` passes it on to the
`IndexedAttestation` unchanged. Bytes beyond the signatures of the attesters
fail the length check of `is_valid_indexed_attestation`.

```python
class Attestation(ProgressiveContainer):
    ACTIVE_FIELDS = active_fields(width=4)

    aggregation_bits: AggregationBits
    data: AttestationData
    # [Modified in PQ]
    signature: XMSSSignatures
    committee_bits: CommitteeBits
```

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/beacon-chain.md`, line 669](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/beacon-chain.md#L669)

*[Modified in PQ:EIP8530]*

```python
class Attestation(ProgressiveContainer):
    ACTIVE_FIELDS = active_fields(width=4, gaps=(2,))

    aggregation_bits: AggregationBits
    data: AttestationData
    # [Modified in PQ:EIP8530]
    # Removed `signature`
    committee_bits: CommitteeBits
```

</details>

#### `IndexedAttestation`

> **Source:** [fast spec, lines 443–459](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L443).

*[Modified in PQ]*

*Note*: `signature` holds one XMSS signature for each of `attesting_indices`, in
the same order.

```python
class IndexedAttestation(ProgressiveContainer):
    ACTIVE_FIELDS = active_fields(width=3)

    attesting_indices: AttestingIndices
    data: AttestationData
    # [Modified in PQ]
    signature: XMSSSignatures
```

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/beacon-chain.md`, line 872](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/beacon-chain.md#L872)

*[Modified in PQ:EIP8530]*

```python
class IndexedAttestation(ProgressiveContainer):
    ACTIVE_FIELDS = active_fields(width=4, gaps=(2,))

    attesting_indices: AttestingIndices
    data: AttestationData
    # [Modified in PQ:EIP8530]
    # Removed `signature`
    # [New in PQ:EIP8530]
    proof: AttestationProof
```

</details>

#### `BeaconBlockBody`

> **Source:** [fast spec, lines 473–498](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L473).

*[Modified in PQ]*

```python
class BeaconBlockBody(ProgressiveContainer):
    ACTIVE_FIELDS = active_fields(width=13, gaps=(1, 6, 7, 8, 9, 11))

    # [Modified in PQ]
    randao_reveal: VRFProof
    graffiti: Bytes32
    proposer_slashings: ProposerSlashings
    attester_slashings: AttesterSlashings
    attestations: Attestations
    # [Modified in PQ]
    # Removed `voluntary_exits`
    # [Modified in PQ]
    # Removed `sync_aggregate`
    # [Modified in PQ]
    # Removed `bls_to_execution_changes`
    signed_execution_payload_bid: SignedExecutionPayloadBid
    # [Modified in PQ]
    # Removed `payload_attestations`
    parent_execution_requests: ExecutionRequests
```

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/beacon-chain.md`, line 684](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/beacon-chain.md#L684)

*[Modified in PQ:EIP8530:EIPXXXX]*

```python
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
```

</details>

#### `ExecutionRequests`

> **Source:** [fast spec, lines 499–519](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L499).

*[Modified in PQ]*

```python
class ExecutionRequests(ProgressiveContainer):
    ACTIVE_FIELDS = active_fields(width=9)

    deposits: DepositRequests
    withdrawals: WithdrawalRequests
    consolidations: ConsolidationRequests
    builder_deposits: BuilderDepositRequests
    builder_exits: BuilderExitRequests
    validator_pq_registrations: ValidatorPQRegistrationRequests
    builder_pq_registrations: BuilderPQRegistrationRequests
    # [New in PQ]
    voluntary_exits: VoluntaryExitRequests
    # [New in PQ:EIP8205]
    validator_preregistrations: ValidatorPreregistrationRequests
```

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/beacon-chain.md`, line 844](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/beacon-chain.md#L844)

*[Modified in PQ:EIP8205:EIPXXXX]*

*Note*: The PQ registration request lists are kept but no longer processed. They
let the first PQ block carry the requests of a full parent from before the fork,
and are empty for every later parent, since the execution layer no longer
produces them.

```python
class ExecutionRequests(ProgressiveContainer):
    ACTIVE_FIELDS = active_fields(width=10)

    deposits: DepositRequests
    withdrawals: WithdrawalRequests
    consolidations: ConsolidationRequests
    builder_deposits: BuilderDepositRequests
    builder_exits: BuilderExitRequests
    validator_pq_registrations: ValidatorPQRegistrationRequests
    builder_pq_registrations: BuilderPQRegistrationRequests
    # [New in PQ:EIP8205]
    validator_preregistrations: ValidatorPreregistrationRequests
    # [New in PQ:EIP8205]
    builder_preregistrations: BuilderPreregistrationRequests
    # [New in PQ:EIPXXXX]
    voluntary_exits: VoluntaryExitRequests
```

</details>

#### `BeaconState`

> **Source:** [fast spec, lines 520–582](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L520).

*[Modified in PQ]*

*Note*: `validator_pq_registrations` and `builder_pq_registrations` hold the
XMSS public keys of the validators and builders that registered, and of the
validators that entered by deposit after the upgrade, which every signature
after the upgrade is verified against, and the VRF roots of the validators.

```python
class BeaconState(ProgressiveContainer):
    ACTIVE_FIELDS = active_fields(width=49, gaps=(8, 9, 10, 22, 23, 28))

    genesis_time: Uint64
    genesis_validators_root: Root
    slot: Slot
    fork: Fork
    latest_block_header: BeaconBlockHeader
    block_roots: BlockRoots
    state_roots: StateRoots
    historical_roots: HistoricalRoots
    validators: Validators
    balances: Balances
    randao_mixes: RandaoMixes
    slashings: Slashings
    previous_epoch_participation: EpochParticipation
    current_epoch_participation: EpochParticipation
    justification_bits: JustificationBits
    previous_justified_checkpoint: Checkpoint
    current_justified_checkpoint: Checkpoint
    finalized_checkpoint: Checkpoint
    inactivity_scores: InactivityScores
    # [Modified in PQ]
    # Removed `current_sync_committee`
    # [Modified in PQ]
    # Removed `next_sync_committee`
    latest_block_hash: Hash32
    next_withdrawal_index: WithdrawalIndex
    next_withdrawal_validator_index: ValidatorIndex
    historical_summaries: HistoricalSummaries
    deposit_balance_to_consume: Gwei
    exit_balance_to_consume: Gwei
    earliest_exit_epoch: Epoch
    consolidation_balance_to_consume: Gwei
    earliest_consolidation_epoch: Epoch
    pending_deposits: PendingDeposits
    pending_partial_withdrawals: PendingPartialWithdrawals
    pending_consolidations: PendingConsolidations
    proposer_lookahead: ProposerLookahead
    builders: Builders
    next_withdrawal_builder_index: BuilderIndex
    execution_payload_availability: ExecutionPayloadAvailability
    builder_pending_payments: BuilderPendingPayments
    builder_pending_withdrawals: BuilderPendingWithdrawals
    latest_execution_payload_bid: ExecutionPayloadBid
    payload_expected_withdrawals: Withdrawals
    ptc_window: PayloadTimelinessCommitteeWindow
    validator_pq_registrations: ValidatorPQRegistrations
    builder_pq_registrations: BuilderPQRegistrations
    # [New in PQ:EIP8205]
    validator_preregistrations: ValidatorPreregistrations
```

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/beacon-chain.md`, line 712](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/beacon-chain.md#L712)

*[Modified in PQ:EIP8205:EIP8530]*

```python
class BeaconState(ProgressiveContainer):
    ACTIVE_FIELDS = active_fields(width=51, gaps=(8, 9, 10, 22, 23, 28, 46, 47))

    genesis_time: Uint64
    genesis_validators_root: Root
    slot: Slot
    fork: Fork
    latest_block_header: BeaconBlockHeader
    block_roots: BlockRoots
    state_roots: StateRoots
    historical_roots: HistoricalRoots
    validators: Validators
    balances: Balances
    randao_mixes: RandaoMixes
    slashings: Slashings
    previous_epoch_participation: EpochParticipation
    current_epoch_participation: EpochParticipation
    justification_bits: JustificationBits
    previous_justified_checkpoint: Checkpoint
    current_justified_checkpoint: Checkpoint
    finalized_checkpoint: Checkpoint
    inactivity_scores: InactivityScores
    # [Modified in PQ:EIP8530]
    # Removed `current_sync_committee`
    # [Modified in PQ:EIP8530]
    # Removed `next_sync_committee`
    latest_block_hash: Hash32
    next_withdrawal_index: WithdrawalIndex
    next_withdrawal_validator_index: ValidatorIndex
    historical_summaries: HistoricalSummaries
    deposit_balance_to_consume: Gwei
    exit_balance_to_consume: Gwei
    earliest_exit_epoch: Epoch
    consolidation_balance_to_consume: Gwei
    earliest_consolidation_epoch: Epoch
    pending_deposits: PendingDeposits
    pending_partial_withdrawals: PendingPartialWithdrawals
    pending_consolidations: PendingConsolidations
    proposer_lookahead: ProposerLookahead
    builders: Builders
    next_withdrawal_builder_index: BuilderIndex
    execution_payload_availability: ExecutionPayloadAvailability
    builder_pending_payments: BuilderPendingPayments
    builder_pending_withdrawals: BuilderPendingWithdrawals
    latest_execution_payload_bid: ExecutionPayloadBid
    payload_expected_withdrawals: Withdrawals
    ptc_window: PayloadTimelinessCommitteeWindow
    # [Modified in PQ:EIP8530]
    # Removed `validator_pq_registrations`
    # [Modified in PQ:EIP8530]
    # Removed `builder_pq_registrations`
    # [New in PQ:EIP8205]
    validator_preregistrations: ValidatorPreregistrations
    # [New in PQ:EIP8205]
    builder_preregistrations: BuilderPreregistrations
    # [New in PQ:EIP8530]
    aggregation_committee_window: AggregationCommitteeWindow
```

</details>

## Helpers

### Predicates

#### New `is_replaced_validator`

> **Source:** [fast spec, lines 765–781](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L765).

*[New in PQ]*

*Note*: A validator that a new validator replaces keeps its activation epoch, so
it stays slashable, and its `activation_eligibility_epoch` is set to the epoch
at which it leaves the active set. Every other validator is made eligible before
it is activated.

```python
def is_replaced_validator(validator: Validator) -> bool:
    """
    Check if ``validator`` is replaced, or is being replaced.
    """
    return validator.activation_epoch < validator.activation_eligibility_epoch
```

> **Review note:** No same-named effective unit appears in the regular-PQ comparison for `is_replaced_validator`. This does not rule out differently named machinery serving a related purpose.

#### New `is_unscheduled_reserve_validator`

> **Source:** [fast spec, lines 782–800](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L782).

*[New in PQ]*

*Note*: A validator that is eligible but neither activated nor exiting is in the
reserve, with no activation scheduled.

```python
def is_unscheduled_reserve_validator(validator: Validator) -> bool:
    """
    Check if ``validator`` is in the reserve with no activation scheduled.
    """
    return (
        validator.activation_eligibility_epoch < FAR_FUTURE_EPOCH
        and validator.activation_epoch == FAR_FUTURE_EPOCH
        and validator.exit_epoch == FAR_FUTURE_EPOCH
    )
```

> **Review note:** No same-named effective unit appears in the regular-PQ comparison for `is_unscheduled_reserve_validator`. This does not rule out differently named machinery serving a related purpose.

#### Modified `is_active_validator`

> **Source:** [fast spec, lines 801–817](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L801).

*[Modified in PQ]*

```python
def is_active_validator(validator: Validator, epoch: Epoch) -> bool:
    """
    Check if ``validator`` is active.
    """
    # [New in PQ]
    # A replaced validator leaves the active set when the validator replacing it
    # joins
    if is_replaced_validator(validator) and validator.activation_eligibility_epoch <= epoch:
        return False
    return validator.activation_epoch <= epoch < validator.exit_epoch
```

<details>
<summary>Regular PQ counterpart (inherited from phase0)</summary>

[Source: `specs/phase0/beacon-chain.md`, line 1088](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/phase0/beacon-chain.md#L1088)

```python
def is_active_validator(validator: Validator, epoch: Epoch) -> bool:
    """
    Check if ``validator`` is active.
    """
    return validator.activation_epoch <= epoch < validator.exit_epoch
```

</details>

#### Modified `get_max_effective_balance`

> **Source:** [fast spec, lines 818–842](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L818).

*[Modified in PQ]*

*Note*: The effective balance of a validator in the reserve with no activation
scheduled, or of a replaced validator, does not grow, so the sweep withdraws a
top-up that does not make it enter, and its rewards.

```python
def get_max_effective_balance(validator: Validator) -> Gwei:
    """
    Get max effective balance for ``validator``.
    """
    # [New in PQ]
    if is_unscheduled_reserve_validator(validator):
        return validator.effective_balance
    # [New in PQ]
    if is_replaced_validator(validator) and validator.exit_epoch == FAR_FUTURE_EPOCH:
        return validator.effective_balance
    if has_compounding_withdrawal_credential(validator):
        return MAX_EFFECTIVE_BALANCE_ELECTRA
    else:
        return MIN_ACTIVATION_BALANCE
```

<details>
<summary>Regular PQ counterpart (inherited from electra)</summary>

[Source: `specs/electra/beacon-chain.md`, line 741](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/electra/beacon-chain.md#L741)

```python
def get_max_effective_balance(validator: Validator) -> Gwei:
    """
    Get max effective balance for ``validator``.
    """
    if has_compounding_withdrawal_credential(validator):
        return MAX_EFFECTIVE_BALANCE_ELECTRA
    else:
        return MIN_ACTIVATION_BALANCE
```

</details>

#### Modified `is_valid_indexed_attestation`

> **Source:** [fast spec, lines 868–901](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L868).

*[Modified in PQ]*

```python
def is_valid_indexed_attestation(
    state: BeaconState, indexed_attestation: IndexedAttestation
) -> bool:
    """
    Check if ``indexed_attestation`` is not empty, has sorted and unique indices and has a valid signature for each index.
    """
    # Verify indices are sorted and unique
    indices = indexed_attestation.attesting_indices
    if (
        len(indices) == 0
        or len(indices) > MAX_VALIDATORS_PER_COMMITTEE * MAX_COMMITTEES_PER_SLOT
        or list(indices) != sorted(set(indices))
    ):
        return False
    # [Modified in PQ]
    # Verify one signature for each index
    if len(indexed_attestation.signature) != len(indices) * XMSS_SIGNATURE_SIZE:
        return False
    domain = get_domain(state, DOMAIN_BEACON_ATTESTER, indexed_attestation.data.target.epoch)
    signing_root = compute_signing_root(indexed_attestation.data, domain)
    for i, index in enumerate(indices):
        signature = XMSSSignature(
            indexed_attestation.signature[i * XMSS_SIGNATURE_SIZE : (i + 1) * XMSS_SIGNATURE_SIZE]
        )
        if not xmss_verify(get_validator_xmss_pubkey(state, index), signing_root, signature):
            return False
    return True
```

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/beacon-chain.md`, line 1409](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/beacon-chain.md#L1409)

*[Modified in PQ:EIP8530]*

*Note*: The `proof` of an indexed attestation proves one statement, over the
public keys of its attesting indices in order.

```python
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
```

</details>

#### New `is_reserve_validator`

> **Source:** [fast spec, lines 902–948](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L902).

*[New in PQ]*

*Note*: The upgrade moves a validator to the reserve by making it not yet
active, with no exit or withdrawable epoch, so every such validator is in the
reserve, until it exits or is activated into a free seat. A full exit from the
reserve sets both epochs to the next epoch, so a validator leaves the reserve
only at an epoch boundary, and the stake the base reward counts does not change
within an epoch. Every other exit sets a withdrawable epoch later than the exit
epoch, so a validator that was exited without ever being active, such as one
that did not register and was pending at the upgrade, or one created after the
upgrade, is never in the reserve. This relies on
`MIN_VALIDATOR_WITHDRAWABILITY_DELAY` and
`UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY` being nonzero.

A validator that enters by deposit is scheduled with an eligibility epoch after
the upgrade, and is not in the reserve before its activation epoch. A replaced
validator is in the reserve from when it leaves the active set until its exit
epoch, and, unlike the rest of the reserve, can still be slashed.

```python
def is_reserve_validator(validator: Validator, epoch: Epoch) -> bool:
    """
    Check if ``validator`` is in the reserve at ``epoch``.
    """
    # A replaced validator is in the reserve from when it leaves the active set
    # until its exit epoch
    if is_replaced_validator(validator):
        return validator.activation_eligibility_epoch <= epoch < validator.exit_epoch
    # An activated validator is not in the reserve
    if validator.activation_epoch <= epoch:
        return False
    # A validator scheduled to enter by a deposit, whose eligibility epoch is
    # after the upgrade, is not in the reserve before its activation epoch
    if (
        has_seat_validator(validator, epoch)
        and validator.activation_eligibility_epoch > PQ_FORK_EPOCH
    ):
        return False
    # A validator not yet active, moved to the reserve at the upgrade or
    # scheduled to fill a seat by refill: in the reserve while not exiting,
    # and after a full exit request until its exit epoch, which is also its
    # withdrawable epoch
    return epoch < validator.exit_epoch == validator.withdrawable_epoch
```

> **Review note:** No same-named effective unit appears in the regular-PQ comparison for `is_reserve_validator`. This does not rule out differently named machinery serving a related purpose.

#### New `has_seat_validator`

> **Source:** [fast spec, lines 949–971](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L949).

*[New in PQ]*

*Note*: A seat in the active set is held by a validator that is active or
scheduled to be, until its exit epoch.

```python
def has_seat_validator(validator: Validator, epoch: Epoch) -> bool:
    """
    Check if ``validator`` holds a seat in the active set at ``epoch``.
    """
    # A validator that has exited holds no seat, including one that the upgrade
    # exited while it was scheduled to be activated
    if validator.exit_epoch <= epoch:
        return False
    # A replaced validator gives its seat to the validator replacing it
    if is_replaced_validator(validator):
        return False
    # An active validator, or one scheduled to fill a seat, holds one
    return validator.activation_epoch != FAR_FUTURE_EPOCH
```

> **Review note:** No same-named effective unit appears in the regular-PQ comparison for `has_seat_validator`. This does not rule out differently named machinery serving a related purpose.

#### New `is_refill_candidate`

> **Source:** [fast spec, lines 972–999](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L972).

*[New in PQ]*

*Note*: The validators that can fill a seat that exits free are those in the
reserve whose `activation_eligibility_epoch` the upgrade set to `PQ_FORK_EPOCH`,
which are the registered ones, once the upgrade epoch is finalized, and the
replaced validators, once they have left the active set. A validator that did
not register keeps an earlier eligibility epoch: it has no key to sign with.

```python
def is_refill_candidate(state: BeaconState, validator: Validator) -> bool:
    """
    Check if ``validator`` can fill a seat that exits free.
    """
    # A validator that is exiting cannot
    if validator.exit_epoch != FAR_FUTURE_EPOCH:
        return False
    # A replaced validator, once it has left the active set
    if is_replaced_validator(validator):
        return validator.activation_eligibility_epoch < get_current_epoch(state)
    # A registered validator in the reserve, once the upgrade epoch is finalized
    return (
        is_eligible_for_activation(state, validator)
        and validator.activation_eligibility_epoch == PQ_FORK_EPOCH
    )
```

> **Review note:** No same-named effective unit appears in the regular-PQ comparison for `is_refill_candidate`. This does not rule out differently named machinery serving a related purpose.

### Beacon state accessors

#### New `get_reserve_validator_indices`

> **Source:** [fast spec, lines 1057–1072](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L1057).

*[New in PQ]*

```python
def get_reserve_validator_indices(state: BeaconState, epoch: Epoch) -> Sequence[ValidatorIndex]:
    """
    Return the indices of the validators in the reserve at ``epoch``.
    """
    return [
        ValidatorIndex(index)
        for index, validator in enumerate(state.validators)
        if is_reserve_validator(validator, epoch)
    ]
```

> **Review note:** No same-named effective unit appears in the regular-PQ comparison for `get_reserve_validator_indices`. This does not rule out differently named machinery serving a related purpose.

#### New `get_total_reserve_balance`

> **Source:** [fast spec, lines 1073–1090](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L1073).

*[New in PQ]*

```python
def get_total_reserve_balance(state: BeaconState) -> Gwei:
    """
    Return the combined effective balance of the validators in the reserve
    at the current epoch.
    """
    return Gwei(
        sum(
            state.validators[index].effective_balance
            for index in get_reserve_validator_indices(state, get_current_epoch(state))
        )
    )
```

> **Review note:** No same-named effective unit appears in the regular-PQ comparison for `get_total_reserve_balance`. This does not rule out differently named machinery serving a related purpose.

#### New `get_smallest_active_validator_index`

> **Source:** [fast spec, lines 1091–1120](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L1091).

*[New in PQ]*

*Note*: Only an active validator that is neither exiting nor replaced can be
replaced. Of those with the smallest effective balance, the one with the highest
index is returned, as the upgrade keeps lower indices. When every active
validator is exiting or replaced, there is none.

```python
def get_smallest_active_validator_index(state: BeaconState) -> ValidatorIndex | None:
    """
    Return the index of the active validator that a new validator replaces.
    """
    current_epoch = get_current_epoch(state)
    replaceable_indices = [
        ValidatorIndex(index)
        for index, validator in enumerate(state.validators)
        if is_active_validator(validator, current_epoch)
        and validator.exit_epoch == FAR_FUTURE_EPOCH
        and not is_replaced_validator(validator)
    ]
    if len(replaceable_indices) == 0:
        return None
    return min(
        replaceable_indices,
        key=lambda i: (state.validators[i].effective_balance, len(state.validators) - i),
    )
```

> **Review note:** No same-named effective unit appears in the regular-PQ comparison for `get_smallest_active_validator_index`. This does not rule out differently named machinery serving a related purpose.

#### New `get_attestation_signature_count`

> **Source:** [fast spec, lines 1121–1140](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L1121).

*[New in PQ]*

```python
def get_attestation_signature_count(body: BeaconBlockBody) -> Uint64:
    """
    Return the number of attestation signatures that ``body`` carries, in its
    attestations and its attester slashings.
    """
    return Uint64(
        sum(get_set_bit_count(attestation.aggregation_bits) for attestation in body.attestations)
        + sum(
            len(attester_slashing.attestation_1.attesting_indices)
            + len(attester_slashing.attestation_2.attesting_indices)
            for attester_slashing in body.attester_slashings
        )
    )
```

> **Review note:** No same-named effective unit appears in the regular-PQ comparison for `get_attestation_signature_count`. This does not rule out differently named machinery serving a related purpose.

#### Modified `get_base_reward_per_increment`

> **Source:** [fast spec, lines 1141–1158](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L1141).

*[Modified in PQ]*

*Note*: The base reward follows the curve over the stake of the active set and
the reserve together, so moving a validator to the reserve changes no other
validator's base reward.

```python
def get_base_reward_per_increment(state: BeaconState) -> Gwei:
    return Gwei(
        EFFECTIVE_BALANCE_INCREMENT
        * BASE_REWARD_FACTOR
        # [Modified in PQ]
        // integer_squareroot(get_total_active_balance(state) + get_total_reserve_balance(state))
    )
```

<details>
<summary>Regular PQ counterpart (inherited from altair)</summary>

[Source: `specs/altair/beacon-chain.md`, line 366](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/altair/beacon-chain.md#L366)

```python
def get_base_reward_per_increment(state: BeaconState) -> Gwei:
    return Gwei(
        EFFECTIVE_BALANCE_INCREMENT
        * BASE_REWARD_FACTOR
        // integer_squareroot(get_total_active_balance(state))
    )
```

</details>

### Beacon state mutators

#### New `initiate_reserve_exit`

> **Source:** [fast spec, lines 1178–1208](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L1178).

*[New in PQ]*

*Note*: A validator in the reserve casts no votes and cannot be slashed, so its
exit consumes no churn and it is withdrawable at the next epoch, when it leaves
the reserve. One already scheduled to fill a seat is in the shuffling of its
activation epoch, so it exits as an active validator does.

```python
def initiate_reserve_exit(state: BeaconState, index: ValidatorIndex) -> bool:
    """
    Exit the validator at ``index`` at the next epoch if it is in the reserve
    with no activation scheduled, and return whether it was.
    """
    validator = state.validators[index]
    current_epoch = get_current_epoch(state)
    if not is_reserve_validator(validator, current_epoch):
        return False
    if has_seat_validator(validator, current_epoch):
        return False
    # [New in PQ]
    # A replaced validator can still be slashed, so it exits as an active
    # validator does
    if is_replaced_validator(validator):
        return False
    validator.exit_epoch = current_epoch + 1
    validator.withdrawable_epoch = current_epoch + 1
    return True
```

> **Review note:** No same-named effective unit appears in the regular-PQ comparison for `initiate_reserve_exit`. This does not rule out differently named machinery serving a related purpose.

#### New `move_to_active_validator`

> **Source:** [fast spec, lines 1285–1309](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L1285).

*[New in PQ]*

*Note*: A validator is activated at the consolidation epoch for
`effective_balance`, which `compute_weak_subjectivity_period` counts in full, so
the weak subjectivity period still holds. A replaced validator returns as one
that the upgrade marked.

```python
def move_to_active_validator(
    state: BeaconState, index: ValidatorIndex, effective_balance: Gwei
) -> None:
    """
    Schedule the activation of the validator at ``index``, booked on
    consolidation churn for ``effective_balance``.
    """
    validator = state.validators[index]
    if is_replaced_validator(validator):
        validator.activation_eligibility_epoch = PQ_FORK_EPOCH
    validator.activation_epoch = compute_consolidation_epoch_and_update_churn(
        state, effective_balance
    )
```

> **Review note:** No same-named effective unit appears in the regular-PQ comparison for `move_to_active_validator`. This does not rule out differently named machinery serving a related purpose.

#### New `replace_smallest_active_validator`

> **Source:** [fast spec, lines 1310–1343](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L1310).

*[New in PQ]*

*Note*: The replaced validator leaves the active set at the epoch the entering
validator joins it, with no churn of its own. The entering validator must hold
strictly more than the replaced validator, so the amount booked for it is the
larger of the two effective balances, and the weak subjectivity period still
holds. As for refill, no validator enters while consolidations stop, when the
churn is too small for a single validator.

```python
def replace_smallest_active_validator(
    state: BeaconState, index: ValidatorIndex, effective_balance: Gwei
) -> bool:
    """
    Activate the validator at ``index`` in place of the smallest active
    validator if ``effective_balance`` is larger, and return whether it was.
    """
    if get_consolidation_churn_limit(state) <= MIN_ACTIVATION_BALANCE:
        return False
    smallest = get_smallest_active_validator_index(state)
    if smallest is None:
        return False
    if effective_balance <= state.validators[smallest].effective_balance:
        return False
    move_to_active_validator(state, index, effective_balance)
    # The smallest validator is replaced: it leaves the active set when the new
    # validator joins it
    validator = state.validators[index]
    state.validators[smallest].activation_eligibility_epoch = validator.activation_epoch
    return True
```

> **Review note:** No same-named effective unit appears in the regular-PQ comparison for `replace_smallest_active_validator`. This does not rule out differently named machinery serving a related purpose.

## Beacon chain state transition function

### Epoch processing

#### Modified `process_epoch`

> **Source:** [fast spec, lines 1384–1412](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L1384).

*[Modified in PQ]*

```python
def process_epoch(state: BeaconState) -> None:
    process_justification_and_finalization(state)
    process_inactivity_updates(state)
    process_rewards_and_penalties(state)
    # [New in PQ]
    process_reserve_rewards(state)
    process_registry_updates(state)
    process_slashings(state)
    process_pending_deposits(state)
    process_pending_consolidations(state)
    process_builder_pending_payments(state)
    process_effective_balance_updates(state)
    process_slashings_reset(state)
    process_randao_mixes_reset(state)
    process_historical_summaries_update(state)
    process_participation_flag_updates(state)
    # [Modified in PQ]
    # Removed `process_sync_committee_updates`
    process_proposer_lookahead(state)
    process_ptc_window(state)
    # [New in PQ:EIP8205]
    process_preregistration_expiry(state)
```

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/beacon-chain.md`, line 1885](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/beacon-chain.md#L1885)

*[Modified in PQ:EIP8205:EIP8530]*

```python
def process_epoch(state: BeaconState) -> None:
    process_justification_and_finalization(state)
    process_inactivity_updates(state)
    process_rewards_and_penalties(state)
    process_registry_updates(state)
    process_slashings(state)
    process_pending_deposits(state)
    process_pending_consolidations(state)
    process_builder_pending_payments(state)
    process_effective_balance_updates(state)
    process_slashings_reset(state)
    process_randao_mixes_reset(state)
    process_historical_summaries_update(state)
    process_participation_flag_updates(state)
    # [Modified in PQ:EIP8530]
    # Removed `process_sync_committee_updates`
    process_proposer_lookahead(state)
    process_ptc_window(state)
    # [New in PQ:EIP8530]
    process_aggregation_committee_window(state)
    # [New in PQ:EIP8205]
    process_preregistration_expiry(state)
```

</details>

#### New `process_reserve_rewards`

> **Source:** [fast spec, lines 1413–1451](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L1413).

*[New in PQ]*

*Note*: A validator in the reserve is paid each flag's reward of an active
validator that attested in the previous epoch, on its own effective balance,
less `1 / RESERVE_REWARD_QUOTIENT` of it. It is paid nothing in a leak or in the
genesis epoch, and never penalized. A flag's participating balance is
`get_total_balance`, which is at least `EFFECTIVE_BALANCE_INCREMENT` even when
nobody attested.

```python
def process_reserve_rewards(state: BeaconState) -> None:
    # No rewards are paid in the genesis epoch, as in `process_rewards_and_penalties`
    if get_current_epoch(state) == GENESIS_EPOCH:
        return
    if is_in_inactivity_leak(state):
        return
    previous_epoch = get_previous_epoch(state)
    active_increments = get_total_active_balance(state) // EFFECTIVE_BALANCE_INCREMENT
    participating_increments = [
        get_total_balance(
            state, get_unslashed_participating_indices(state, flag_index, previous_epoch)
        )
        // EFFECTIVE_BALANCE_INCREMENT
        for flag_index in range(len(PARTICIPATION_FLAG_WEIGHTS))
    ]
    for index in get_reserve_validator_indices(state, previous_epoch):
        # A replaced validator that is slashed is paid nothing
        if state.validators[index].slashed:
            continue
        base_reward = get_base_reward(state, index)
        reward = Gwei(0)
        for flag_index, weight in enumerate(PARTICIPATION_FLAG_WEIGHTS):
            reward_numerator = base_reward * weight * participating_increments[flag_index]
            reward += reward_numerator // (active_increments * WEIGHT_DENOMINATOR)
        increase_balance(state, index, reward - reward // RESERVE_REWARD_QUOTIENT)
```

> **Review note:** No same-named effective unit appears in the regular-PQ comparison for `process_reserve_rewards`. This does not rule out differently named machinery serving a related purpose.

#### Modified `process_registry_updates`

> **Source:** [fast spec, lines 1452–1505](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L1452).

*[Modified in PQ]*

*Note*: Free seats go to the refill candidates, largest effective balance first
and then lowest index. As for activations before the upgrade, a validator needs
`MIN_ACTIVATION_BALANCE`, so that it is not ejected once active. Each is charged
to consolidation churn, which `compute_weak_subjectivity_period` counts in full,
so the weak subjectivity period still holds, and its activation epoch is the
consolidation epoch. Activations stop while consolidations do, when the churn is
too small for a single validator.

```python
def process_registry_updates(state: BeaconState) -> None:
    current_epoch = get_current_epoch(state)

    # Process activation eligibility and ejections
    for index, validator in enumerate(state.validators):
        if is_eligible_for_activation_queue(validator):
            validator.activation_eligibility_epoch = current_epoch + 1
        elif (
            is_active_validator(validator, current_epoch)
            and validator.effective_balance <= EJECTION_BALANCE
        ):
            initiate_validator_exit(state, ValidatorIndex(index))
        # [Modified in PQ]
        # Removed activations

    # [New in PQ]
    # Fill the seats that exits free from the registered validators of the reserve
    if get_consolidation_churn_limit(state) <= MIN_ACTIVATION_BALANCE:
        return
    seats_taken = len([
        validator for validator in state.validators if has_seat_validator(validator, current_epoch)
    ])
    if seats_taken >= MAX_ACTIVE_VALIDATORS:
        return
    open_seats = MAX_ACTIVE_VALIDATORS - seats_taken
    candidates = [
        ValidatorIndex(index)
        for index, validator in enumerate(state.validators)
        if is_refill_candidate(state, validator)
        and validator.effective_balance >= MIN_ACTIVATION_BALANCE
    ]
    candidates.sort(
        key=lambda index: (
            MAX_EFFECTIVE_BALANCE_ELECTRA - state.validators[index].effective_balance,
            index,
        )
    )
    for index in candidates[:open_seats]:
        move_to_active_validator(state, index, state.validators[index].effective_balance)
```

<details>
<summary>Regular PQ counterpart (inherited from electra)</summary>

[Source: `specs/electra/beacon-chain.md`, line 1071](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/electra/beacon-chain.md#L1071)

*Note*: The function `process_registry_updates` is modified to use the updated
definitions of `initiate_validator_exit` and `is_eligible_for_activation_queue`,
changes how the activation epochs are computed for eligible validators, and
processes activations in the same loop as activation eligibility updates and
ejections.

```python
def process_registry_updates(state: BeaconState) -> None:
    current_epoch = get_current_epoch(state)
    activation_epoch = compute_activation_exit_epoch(current_epoch)

    # Process activation eligibility, ejections, and activations
    for index, validator in enumerate(state.validators):
        # [Modified in Electra:EIP7251]
        if is_eligible_for_activation_queue(validator):
            validator.activation_eligibility_epoch = current_epoch + 1
        elif (
            is_active_validator(validator, current_epoch)
            and validator.effective_balance <= EJECTION_BALANCE
        ):
            # [Modified in Electra:EIP7251]
            initiate_validator_exit(state, ValidatorIndex(index))
        elif is_eligible_for_activation(state, validator):
            validator.activation_epoch = activation_epoch
```

</details>

#### Modified `apply_pending_deposit`

> **Source:** [fast spec, lines 1506–1598](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L1506).

*[Modified in PQ]*

*Note*: A new validator named by `XMSS_DEPOSIT_PREFIX` replaces the smallest
active validator if its key is not already registered, it holds at least
`MIN_ACTIVATION_BALANCE` and its effective balance is larger, as
`replace_smallest_active_validator` decides. A deposit carries no signature, so
it is not verified; the VRF root is the first 32 bytes of its signature field.
Every other new validator is exited at once, without consuming exit churn since
it was never active, and becomes withdrawable after
`MIN_VALIDATOR_WITHDRAWABILITY_DELAY` epochs, as after any exit, so the
validator sweep refunds its deposit. A top-up to a refill candidate makes it
replace the smallest active validator in the same way when its effective balance
would be larger.

For a top-up, the effective balance compared and booked is the one the balance
gives, which can differ from the stored one: hysteresis can leave the stored
effective balance up to an increment lower, and a partial withdrawal that
matured since the last update can leave it higher. The weak subjectivity period
still holds. The effective balance is updated in the same epoch processing,
before the validator is activated, so the stake that joins the active set is the
booked amount, plus deposits applied to it since, which are charged to the
deposit churn, and rewards and hysteresis, which are not charged for any
validator. The replaced validator's effective balance does not grow, so the
stake that leaves is less than the booked amount.

```python
def apply_pending_deposit(state: BeaconState, deposit: PendingDeposit) -> None:
    """
    Applies ``deposit`` to the ``state`` without creating validators with BLS withdrawal credentials.
    """
    # [New in PQ]
    current_epoch = get_current_epoch(state)
    validator_pubkeys = [validator.pubkey for validator in state.validators]
    if deposit.pubkey in validator_pubkeys:
        validator_index = ValidatorIndex(validator_pubkeys.index(deposit.pubkey))
        increase_balance(state, validator_index, deposit.amount)
        # [New in PQ]
        validator = state.validators[validator_index]
        if not is_refill_candidate(state, validator):
            return
        balance = state.balances[validator_index]
        max_effective_balance = (
            MAX_EFFECTIVE_BALANCE_ELECTRA
            if has_compounding_withdrawal_credential(validator)
            else MIN_ACTIVATION_BALANCE
        )
        effective_balance = min(
            balance - balance % EFFECTIVE_BALANCE_INCREMENT, max_effective_balance
        )
        replace_smallest_active_validator(state, validator_index, effective_balance)
        return

    # Do not create validators with BLS withdrawal credentials
    if deposit.withdrawal_credentials[:1] == BLS_WITHDRAWAL_PREFIX:
        return
    # [New in PQ]
    is_xmss_deposit = deposit.pubkey[:16] == XMSS_DEPOSIT_PREFIX
    # Verify the deposit signature (proof of possession) which is not checked by the deposit contract
    # [Modified in PQ]
    if not is_xmss_deposit and not is_valid_deposit_signature(
        deposit.pubkey, deposit.withdrawal_credentials, deposit.amount, deposit.signature
    ):
        return
    # [New in PQ]
    index = get_index_for_new_validator(state)
    add_validator_to_registry(state, deposit.pubkey, deposit.withdrawal_credentials, deposit.amount)
    # [New in PQ]
    validator = state.validators[index]
    if is_xmss_deposit:
        xmss_pubkey = XMSSPubkey(deposit.pubkey[16:])
        registered_pubkeys = [
            XMSSPubkey(registration.pq_data[:32])
            for registration in state.validator_pq_registrations
        ]
        if (
            xmss_pubkey not in registered_pubkeys
            and validator.effective_balance >= MIN_ACTIVATION_BALANCE
            and replace_smallest_active_validator(state, index, validator.effective_balance)
        ):
            # Not in the reserve before its activation epoch
            validator.activation_eligibility_epoch = current_epoch + 1
            pq_data = Bytes64(xmss_pubkey + deposit.signature[:32])
            state.validator_pq_registrations.append(
                ValidatorPQRegistration(validator_index=index, pq_data=pq_data)
            )
            return
    # Every other new validator is exited at once
    validator.exit_epoch = current_epoch
    validator.withdrawable_epoch = current_epoch + MIN_VALIDATOR_WITHDRAWABILITY_DELAY
```

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/beacon-chain.md`, line 1966](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/beacon-chain.md#L1966)

*[Modified in PQ:EIP8530]*

*Note*: Deposits carry no signature, so a deposit for a new validator is not
verified. The validator of a legacy deposit is exited at once without consuming
exit churn, since it was never active, and becomes withdrawable after
`MIN_VALIDATOR_WITHDRAWABILITY_DELAY` epochs, as after any exit.

```python
def apply_pending_deposit(state: BeaconState, deposit: PendingDeposit) -> None:
    """
    Applies ``deposit`` to the ``state`` without creating validators with BLS withdrawal credentials.
    """
    # [New in PQ:EIP8530]
    pubkey = compute_deposit_pubkey(deposit.pubkey)
    validator_pubkeys = [validator.pubkey for validator in state.validators]
    # [Modified in PQ:EIP8530]
    if pubkey not in validator_pubkeys:
        # Do not create validators with BLS withdrawal credentials
        if deposit.withdrawal_credentials[:1] == BLS_WITHDRAWAL_PREFIX:
            return
        # [New in PQ:EIP8530]
        index = get_index_for_new_validator(state)
        add_validator_to_registry(
            state,
            # [Modified in PQ:EIP8530]
            pubkey,
            # [New in PQ:EIP8530]
            compute_deposit_vrf_root(deposit),
            deposit.withdrawal_credentials,
            deposit.amount,
        )
        # [New in PQ:EIP8530]
        if is_legacy_pubkey(deposit.pubkey):
            epoch = get_current_epoch(state)
            validator = state.validators[index]
            validator.exit_epoch = epoch
            validator.withdrawable_epoch = epoch + MIN_VALIDATOR_WITHDRAWABILITY_DELAY
    else:
        # [Modified in PQ:EIP8530]
        validator_index = ValidatorIndex(validator_pubkeys.index(pubkey))
        increase_balance(state, validator_index, deposit.amount)
```

</details>

### Block processing

#### Operations

##### Modified `process_operations`

> **Source:** [fast spec, lines 1943–1975](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L1943).

*[Modified in PQ]*

```python
def process_operations(state: BeaconState, body: BeaconBlockBody, parent_slot: Slot) -> None:
    def for_ops(operations: Sequence[Any], fn: Callable[..., None], *args: Any) -> None:
        for operation in operations:
            fn(state, operation, *args)

    assert len(body.proposer_slashings) <= MAX_PROPOSER_SLASHINGS
    assert len(body.attester_slashings) <= MAX_ATTESTER_SLASHINGS_ELECTRA
    assert len(body.attestations) <= MAX_ATTESTATIONS_ELECTRA
    # [New in PQ]
    assert get_attestation_signature_count(body) <= MAX_ATTESTATION_SIGNATURES_PER_BLOCK
    # [Modified in PQ]
    # Removed the voluntary exit limit
    # [Modified in PQ]
    # Removed the BLS to execution change limit
    # [Modified in PQ]
    # Removed the payload attestation limit

    for_ops(body.proposer_slashings, process_proposer_slashing)
    for_ops(body.attester_slashings, process_attester_slashing)
    for_ops(body.attestations, process_attestation, parent_slot)
    # [Modified in PQ]
    # Removed `process_voluntary_exit`
    # [Modified in PQ]
    # Removed `process_bls_to_execution_change`
    # [Modified in PQ]
    # Removed `process_payload_attestation`
```

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/beacon-chain.md`, line 2252](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/beacon-chain.md#L2252)

*[Modified in PQ:EIP8530:EIPXXXX]*

```python
def process_operations(state: BeaconState, body: BeaconBlockBody, parent_slot: Slot) -> None:
    def for_ops(operations: Sequence[Any], fn: Callable[..., None], *args: Any) -> None:
        for operation in operations:
            fn(state, operation, *args)

    assert len(body.proposer_slashings) <= MAX_PROPOSER_SLASHINGS
    assert len(body.attester_slashings) <= MAX_ATTESTER_SLASHINGS_ELECTRA
    # [Modified in PQ:EIP8530]
    assert len(body.attestations) <= MAX_ATTESTATIONS_PQ
    # [Modified in PQ:EIPXXXX]
    # Removed the voluntary exit limit
    # [Modified in PQ:EIP8530]
    # Removed the BLS to execution change limit
    # [Modified in PQ:EIP8530]
    # Removed the payload attestation limit

    for_ops(body.proposer_slashings, process_proposer_slashing)
    for_ops(body.attester_slashings, process_attester_slashing)
    for_ops(body.attestations, process_attestation, parent_slot)
    # [New in PQ:EIP8530]
    process_stark(state, body)
    # [Modified in PQ:EIPXXXX]
    # Removed `process_voluntary_exit`
    # [Modified in PQ:EIP8530]
    # Removed `process_bls_to_execution_change`
    # [Modified in PQ:EIP8530]
    # Removed `process_payload_attestation`
```

</details>

##### Execution-layer withdrawal requests

###### Modified `process_withdrawal_request`

> **Source:** [fast spec, lines 2039–2121](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L2039).

*[Modified in PQ]*

```python
def process_withdrawal_request(state: BeaconState, withdrawal_request: WithdrawalRequest) -> None:
    amount = withdrawal_request.amount
    is_full_exit_request = amount == FULL_EXIT_REQUEST_AMOUNT

    # If partial withdrawal queue is full, only full exits are processed
    if (
        len(state.pending_partial_withdrawals) == PENDING_PARTIAL_WITHDRAWALS_LIMIT
        and not is_full_exit_request
    ):
        return

    validator_pubkeys = [validator.pubkey for validator in state.validators]
    # Verify pubkey exists
    request_pubkey = withdrawal_request.validator_pubkey
    if request_pubkey not in validator_pubkeys:
        return
    index = ValidatorIndex(validator_pubkeys.index(request_pubkey))
    validator = state.validators[index]

    # Verify withdrawal credentials
    has_correct_credential = has_execution_withdrawal_credential(validator)
    is_correct_source_address = (
        validator.withdrawal_credentials[12:] == withdrawal_request.source_address
    )
    if not (has_correct_credential and is_correct_source_address):
        return
    # [New in PQ]
    # A full exit from the reserve takes effect at the next epoch; a partial
    # withdrawal from it is ignored, as it is not active
    if is_full_exit_request and initiate_reserve_exit(state, index):
        return
    # Verify the validator is active
    # [Modified in PQ]
    # A replaced validator exits as an active validator does
    if not (
        is_active_validator(validator, get_current_epoch(state)) or is_replaced_validator(validator)
    ):
        return
    # Verify exit has not been initiated
    if validator.exit_epoch != FAR_FUTURE_EPOCH:
        return
    # Verify the validator has been active long enough
    if get_current_epoch(state) < validator.activation_epoch + SHARD_COMMITTEE_PERIOD:
        return

    pending_balance_to_withdraw = get_pending_balance_to_withdraw(state, index)

    if is_full_exit_request:
        # Only exit validator if it has no pending withdrawals in the queue
        if pending_balance_to_withdraw == 0:
            initiate_validator_exit(state, index)
        return

    has_sufficient_effective_balance = validator.effective_balance >= MIN_ACTIVATION_BALANCE
    has_excess_balance = (
        state.balances[index] > MIN_ACTIVATION_BALANCE + pending_balance_to_withdraw
    )

    # Only allow partial withdrawals with compounding withdrawal credentials
    if (
        has_compounding_withdrawal_credential(validator)
        and has_sufficient_effective_balance
        and has_excess_balance
    ):
        to_withdraw = min(
            state.balances[index] - MIN_ACTIVATION_BALANCE - pending_balance_to_withdraw, amount
        )
        exit_queue_epoch = compute_exit_epoch_and_update_churn(state, to_withdraw)
        withdrawable_epoch = exit_queue_epoch + MIN_VALIDATOR_WITHDRAWABILITY_DELAY
        state.pending_partial_withdrawals.append(
            PendingPartialWithdrawal(
                validator_index=index,
                amount=to_withdraw,
                withdrawable_epoch=withdrawable_epoch,
            )
        )
```

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/beacon-chain.md`, line 2614](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/beacon-chain.md#L2614)

*[Modified in PQ:EIP8530]*

```python
def process_withdrawal_request(state: BeaconState, withdrawal_request: WithdrawalRequest) -> None:
    # [New in PQ:EIP8530]
    if is_legacy_pubkey(withdrawal_request.validator_pubkey):
        return

    amount = withdrawal_request.amount
    is_full_exit_request = amount == FULL_EXIT_REQUEST_AMOUNT

    if (
        len(state.pending_partial_withdrawals) == PENDING_PARTIAL_WITHDRAWALS_LIMIT
        and not is_full_exit_request
    ):
        return

    validator_pubkeys = [validator.pubkey for validator in state.validators]
    # [Modified in PQ:EIP8530]
    request_pubkey = XMSSPubkey(withdrawal_request.validator_pubkey[16:])
    if request_pubkey not in validator_pubkeys:
        return
    index = ValidatorIndex(validator_pubkeys.index(request_pubkey))
    validator = state.validators[index]

    has_correct_credential = has_execution_withdrawal_credential(validator)
    is_correct_source_address = (
        validator.withdrawal_credentials[12:] == withdrawal_request.source_address
    )
    if not (has_correct_credential and is_correct_source_address):
        return
    if not is_active_validator(validator, get_current_epoch(state)):
        return
    if validator.exit_epoch != FAR_FUTURE_EPOCH:
        return
    if get_current_epoch(state) < validator.activation_epoch + SHARD_COMMITTEE_PERIOD:
        return

    pending_balance_to_withdraw = get_pending_balance_to_withdraw(state, index)

    if is_full_exit_request:
        if pending_balance_to_withdraw == 0:
            initiate_validator_exit(state, index)
        return

    has_sufficient_effective_balance = validator.effective_balance >= MIN_ACTIVATION_BALANCE
    has_excess_balance = (
        state.balances[index] > MIN_ACTIVATION_BALANCE + pending_balance_to_withdraw
    )

    if (
        has_compounding_withdrawal_credential(validator)
        and has_sufficient_effective_balance
        and has_excess_balance
    ):
        to_withdraw = min(
            state.balances[index] - MIN_ACTIVATION_BALANCE - pending_balance_to_withdraw, amount
        )
        exit_queue_epoch = compute_exit_epoch_and_update_churn(state, to_withdraw)
        withdrawable_epoch = exit_queue_epoch + MIN_VALIDATOR_WITHDRAWABILITY_DELAY
        state.pending_partial_withdrawals.append(
            PendingPartialWithdrawal(
                validator_index=index,
                amount=to_withdraw,
                withdrawable_epoch=withdrawable_epoch,
            )
        )
```

</details>

##### Voluntary exit requests

###### New `process_voluntary_exit_request`

> **Source:** [fast spec, lines 2164–2204](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#L2164).

*[New in PQ]*

*Note*: The request names the validator by the XMSS public key it registered, so
a validator in the reserve that did not register cannot use it; its withdrawal
address can still ask for a full exit.

```python
def process_voluntary_exit_request(state: BeaconState, request: VoluntaryExitRequest) -> None:
    """
    Initiate the exit of the validator that registered ``request.pubkey`` if
    it can exit.
    """
    validator_indices = [
        registration.validator_index
        for registration in state.validator_pq_registrations
        if XMSSPubkey(registration.pq_data[:32]) == request.pubkey
    ]
    if len(validator_indices) == 0:
        return
    index = validator_indices[0]
    validator = state.validators[index]

    # A validator in the reserve exits at the next epoch
    if initiate_reserve_exit(state, index):
        return
    # A replaced validator exits as an active validator does
    if not (
        is_active_validator(validator, get_current_epoch(state)) or is_replaced_validator(validator)
    ):
        return
    if validator.exit_epoch != FAR_FUTURE_EPOCH:
        return
    if get_current_epoch(state) < validator.activation_epoch + SHARD_COMMITTEE_PERIOD:
        return
    if get_pending_balance_to_withdraw(state, index) != 0:
        return

    initiate_validator_exit(state, index)
```

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/beacon-chain.md`, line 2861](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/beacon-chain.md#L2861)

*[New in PQ:EIPXXXX]*

```python
def process_voluntary_exit_request(state: BeaconState, request: VoluntaryExitRequest) -> None:
    """
    Initiate the exit of the validator with ``request.pubkey`` if it can exit.
    """
    validator_pubkeys = [validator.pubkey for validator in state.validators]
    if request.pubkey not in validator_pubkeys:
        return
    index = ValidatorIndex(validator_pubkeys.index(request.pubkey))
    validator = state.validators[index]

    if not is_active_validator(validator, get_current_epoch(state)):
        return
    if validator.exit_epoch != FAR_FUTURE_EPOCH:
        return
    if get_current_epoch(state) < validator.activation_epoch + SHARD_COMMITTEE_PERIOD:
        return
    if get_pending_balance_to_withdraw(state, index) != 0:
        return

    initiate_validator_exit(state, index)
```

</details>

---

**Scope of this reading view — editorial.** Unselected sections are omitted, including common machinery and some representation/integration changes. This is not an exhaustive semantic diff or an amended normative spec. The pinned originals remain authoritative.

<details>
<summary>Sections omitted from this file</summary>

- New `XMSSPubkey`
- New `XMSSSignature`
- New `VRFProof`
- New `ValidatorPreregistrationRequests`
- New `ValidatorPreregistrations`
- New `VoluntaryExitRequests`
- Modified `PayloadTimelinessCommittee`
- Constants
- XMSS
- VRF
- Deposits
- Execution-layer triggered requests
- Execution
- Time parameters
- `SingleAttestation`
- `PayloadAttestationMessage`
- `SignedBeaconBlock`
- `SignedBeaconBlockHeader`
- `SignedExecutionPayloadBid`
- `SignedExecutionPayloadEnvelope`
- New containers
- `ValidatorPreregistrationRequest`
- `ValidatorPreregistration`
- `VoluntaryExitRequest`
- Crypto
- New `xmss_sign`
- New `xmss_verify`
- Misc
- Modified `compute_ptc`
- New `compute_vrf_leaf`
- New `is_valid_vrf_proof`
- New `get_validator_xmss_pubkey`
- New `get_validator_vrf_root`
- New `get_builder_xmss_pubkey`
- New `get_validator_preregistration`
- Modified `initiate_validator_exit`
- Modified `initiate_validator_consolidation`
- Modified `initiate_builder_exit`
- New `remove_validator_preregistration`
- Modified `verify_block_signature`
- New `process_preregistration_expiry`
- Modified `process_block`
- Modified `process_randao`
- Parent execution payload
- Modified `apply_parent_execution_payload`
- Modified `process_parent_execution_payload`
- Execution payload
- Modified `get_execution_requests_list`
- Modified `verify_execution_payload_envelope_signature`
- Execution payload bid
- Modified `verify_execution_payload_bid_signature`
- Modified `process_execution_payload_bid`
- Modified `process_proposer_slashing`
- Deposit requests
- Modified `process_deposit_request`
- Validator preregistration requests
- New `process_validator_preregistration_request`

</details>
