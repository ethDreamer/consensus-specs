# YeetBLS -- The Beacon Chain

*Note*: This document is a work-in-progress for researchers and implementers.

<!-- mdformat-toc start --slug=github --no-anchors --maxlevel=6 --minlevel=2 -->

- [Introduction](#introduction)
- [Containers](#containers)
  - [Modified `BeaconBlockBody`](#modified-beaconblockbody)
  - [Modified `BeaconState`](#modified-beaconstate)
- [Block processing](#block-processing)
  - [Modified `process_operations`](#modified-process_operations)

<!-- mdformat-toc end -->

## Introduction

YeetBLS inherits [Izar](../izar/beacon-chain.md). After the
[one-time upgrade](fork.md), the withdrawal sweep still processes each validator
under the existing eligibility rules and payload limits. Validators migrated
with the same withdrawal credential share one claim address. The withdrawal key
holder authorizes payment once per credential on the execution layer. The
consensus layer no longer processes BLS withdrawal address changes.

## Containers

### Modified `BeaconBlockBody`

Field 9 becomes a gap. All later fields retain their indices.

```python
class BeaconBlockBody(ProgressiveContainer):
    ACTIVE_FIELDS = active_fields(width=13, gaps=(1, 6, 7, 8, 9, 11))

    randao_reveal: VRFProof
    graffiti: Bytes32
    proposer_slashings: ProposerSlashings
    attester_slashings: AttesterSlashings
    attestations: Attestations
    # [Modified in YeetBLS]
    # Removed `bls_to_execution_changes`
    signed_execution_payload_bid: SignedExecutionPayloadBid
    parent_execution_requests: ExecutionRequests
```

### Modified `BeaconState`

Drop the trailing field at index 51 after deriving the claim addresses.

```python
class BeaconState(ProgressiveContainer):
    ACTIVE_FIELDS = active_fields(width=51, gaps=(8, 9, 10, 22, 23, 28, 34, 46, 47))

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
    latest_block_hash: Hash32
    next_withdrawal_index: WithdrawalIndex
    next_withdrawal_validator_index: ValidatorIndex
    historical_summaries: HistoricalSummaries
    deposit_balance_to_consume: Gwei
    exit_balance_to_consume: Gwei
    earliest_exit_epoch: Epoch
    consolidation_balance_to_consume: Gwei
    earliest_consolidation_epoch: Epoch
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
    attesting_sets: AttestingSets
    core_entry_balance: Gwei
    pending_validator_deposits: PendingValidatorDeposits
    # [Modified in YeetBLS]
    # Removed `legacy_withdrawal_credentials`
```

## Block processing

### Modified `process_operations`

Remove `is_valid_bls_to_execution_change` and `process_bls_to_execution_change`.
The order and signature limits of the remaining operations are unchanged.

```python
def process_operations(state: BeaconState, body: BeaconBlockBody, parent_slot: Slot) -> None:
    def for_ops(operations: Sequence[Any], fn: Callable[..., None], *args: Any) -> None:
        for operation in operations:
            fn(state, operation, *args)

    assert has_valid_signature_counts(body)

    for_ops(body.proposer_slashings, process_proposer_slashing)
    for_ops(body.attester_slashings, process_attester_slashing)
    for_ops(body.attestations, process_attestation, parent_slot)
    orbit_signature_count = get_orbit_attestation_signature_count(state, body)
    assert orbit_signature_count <= MAX_ORBIT_ATTESTATION_SIGNATURES_PER_BLOCK
    # [Modified in YeetBLS]
    # Removed `process_bls_to_execution_change`
```
