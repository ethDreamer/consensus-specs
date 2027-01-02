# YeetBLS -- Networking

*Note*: This document is a work-in-progress for researchers and implementers.

<!-- mdformat-toc start --slug=github --no-anchors --maxlevel=6 --minlevel=2 -->

- [Introduction](#introduction)
- [Helpers](#helpers)
  - [Modified `Seen`](#modified-seen)
  - [Modified `compute_fork_version`](#modified-compute_fork_version)
- [The gossip domain: gossipsub](#the-gossip-domain-gossipsub)
  - [Removed `bls_to_execution_change`](#removed-bls_to_execution_change)
- [The Req/Resp domain](#the-reqresp-domain)

<!-- mdformat-toc end -->

## Introduction

The [Izar networking specification](../izar/p2p-interface.md) applies with the
following changes.

## Helpers

### Modified `Seen`

```python
@dataclass
class Seen:
    proposer_slots: set[tuple[Slot, ValidatorIndex]]
    aggregator_epochs: set[tuple[Epoch, ValidatorIndex]]
    aggregate_data_roots: dict[tuple[Root, CommitteeIndex], set[tuple[bool, ...]]]
    voluntary_exit_indices: set[ValidatorIndex]
    proposer_slashing_indices: set[ValidatorIndex]
    attester_slashing_indices: set[ValidatorIndex]
    attestation_validator_epochs: set[tuple[Epoch, ValidatorIndex]]
    sync_contribution_aggregator_slots: set[tuple[Slot, ValidatorIndex, Uint64]]
    sync_contribution_data: dict[tuple[Slot, Root, Uint64], set[tuple[bool, ...]]]
    sync_message_validator_slots: set[tuple[Slot, ValidatorIndex, Uint64]]
    # [Modified in YeetBLS]
    # Removed `bls_to_execution_change_indices`
    data_column_sidecar_tuples: set[tuple[Root, ColumnIndex]]
    execution_payload_envelopes: set[tuple[Root, BuilderIndex]]
    payload_attestation_validators: set[tuple[Slot, ValidatorIndex]]
    execution_payload_bid_counts: Counter[tuple[Slot, Hash32, Root, BuilderIndex]]
    best_execution_payload_bid: dict[tuple[Slot, Hash32, Root], Gwei]
    proposer_preferences: dict[tuple[Slot, Root], ProposerPreferences]
```

### Modified `compute_fork_version`

```python
def compute_fork_version(epoch: Epoch) -> Version:
    """
    Return the fork version at the given ``epoch``.
    """
    # [New in YeetBLS]
    if epoch >= YEETBLS_FORK_EPOCH:
        return YEETBLS_FORK_VERSION
    if epoch >= IZAR_FORK_EPOCH:
        return IZAR_FORK_VERSION
    if epoch >= HEZE_FORK_EPOCH:
        return HEZE_FORK_VERSION
    if epoch >= GLOAS_FORK_EPOCH:
        return GLOAS_FORK_VERSION
    if epoch >= FULU_FORK_EPOCH:
        return FULU_FORK_VERSION
    if epoch >= ELECTRA_FORK_EPOCH:
        return ELECTRA_FORK_VERSION
    if epoch >= DENEB_FORK_EPOCH:
        return DENEB_FORK_VERSION
    if epoch >= CAPELLA_FORK_EPOCH:
        return CAPELLA_FORK_VERSION
    if epoch >= BELLATRIX_FORK_EPOCH:
        return BELLATRIX_FORK_VERSION
    if epoch >= ALTAIR_FORK_EPOCH:
        return ALTAIR_FORK_VERSION
    return GENESIS_FORK_VERSION
```

## The gossip domain: gossipsub

### Removed `bls_to_execution_change`

There is no `bls_to_execution_change` topic under the YeetBLS fork digest.
Remove `validate_bls_to_execution_change_gossip` for this fork. Nodes MUST NOT
subscribe to or publish on such a topic. Messages on an Izar topic during the
fork transition cannot be included in YeetBLS blocks.

## The Req/Resp domain

Use the YeetBLS fork digest in the response context for the following methods.
Select the context by the slot of each returned object. Continue to use the
original fork's schema for historical data, including Izar blocks with
`bls_to_execution_changes`.

<!-- eth_consensus_specs: skip -->

| Method                                | Chunk SSZ type                           |
| ------------------------------------- | ---------------------------------------- |
| `BeaconBlocksByRange` v2              | `yeetbls.SignedBeaconBlock`              |
| `BeaconBlocksByRoot` v2               | `yeetbls.SignedBeaconBlock`              |
| `BeaconBlocksByHead` v1               | `yeetbls.SignedBeaconBlock`              |
| `ExecutionPayloadEnvelopesByRange` v1 | `yeetbls.SignedExecutionPayloadEnvelope` |
| `ExecutionPayloadEnvelopesByRoot` v1  | `yeetbls.SignedExecutionPayloadEnvelope` |
