# fork-choice.md — fast-path reading view

[Reading guide](README.md) · [Pinned fast original](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/fork-choice.md) · [Pinned regular-PQ original](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/fork-choice.md)

**Review guide — editorial, not specification text.** These excerpts focus on PTC vote accounting and the payload-choice margin. The source derives majority thresholds from each block's actual vote-list length, then adds a stronger margin when votes would overrule an empty-payload choice by the proposer-boost block. The source note under `should_extend_payload` explains the tradeoff. This is separate from the validator-cap lifecycle.

Shared block-handler and store-initialization sections are omitted. The fact that both designs remove in-block PTC votes does not make every downstream fork-choice rule identical.

> **Reading convention:** Below the divider, headings, prose, tables and code are source excerpts. “Review note” and “Source” annotations are editorial. Original `[New in PQ]` / `[Modified in PQ]` labels refer to the source’s parent fork, **not** necessarily to a difference from regular PQ. Shared sections are omitted, but shared context within a selected section is retained. Relative links point to pinned originals.

---

## Introduction

> **Source:** [fast spec, lines 20–29](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/fork-choice.md#L20).

This is the modification of the fork choice accompanying the PQ upgrade.

Blocks no longer carry payload attestations, so the votes of the payload
timeliness committee reach fork choice only from the wire. The committee has
`PTC_SIZE_PQ` members, and its thresholds are taken from the number of votes a
block can receive. A payload vote margin protects a proposer that builds on an
empty payload from members that equivocate their votes.

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/fork-choice.md`, line 21](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/fork-choice.md#L21)

This is the modification of the fork-choice accompanying the PQ upgrade.

Blocks no longer carry payload attestations, so the votes of the payload
timeliness committee reach fork choice only from the wire. Attestations no
longer carry a signature, so `on_attestation` no longer checks one.

</details>

## Handlers

### Modified `on_payload_attestation_message`

> **Source:** [fast spec, lines 102–153](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/fork-choice.md#L102).

*[Modified in PQ]*

```python
def on_payload_attestation_message(
    store: Store,
    ptc_message: PayloadAttestationMessage,
    # [Modified in PQ]
    # Removed `is_from_block`
) -> None:
    """
    Run ``on_payload_attestation_message`` upon receiving a new payload attestation message
    directly on the wire.
    """
    data = ptc_message.data

    # PTC attestation must be for a known block. If block is unknown, delay consideration until the block is found
    assert data.beacon_block_root in store.block_states
    state = store.block_states[data.beacon_block_root]

    # PTC votes can only change the vote for their assigned beacon block, return early otherwise
    if data.slot != state.slot:
        return

    # Get all positions of the attester in the PTC
    ptc_indices = []
    ptc = get_ptc(state, data.slot)
    for ptc_index, validator_index in enumerate(ptc):
        if validator_index == ptc_message.validator_index:
            ptc_indices.append(ptc_index)

    # Check that the attester is from the PTC
    assert len(ptc_indices) > 0

    # [Modified in PQ]
    # Check that the attestation is for the current slot
    assert data.slot == get_current_slot(store)
    # Verify the signature
    domain = get_domain(state, DOMAIN_PTC_ATTESTER, compute_epoch_at_slot(data.slot))
    signing_root = compute_signing_root(data, domain)
    pubkey = get_validator_xmss_pubkey(state, ptc_message.validator_index)
    assert xmss_verify(pubkey, signing_root, ptc_message.signature)

    # Update the votes for the block
    payload_timeliness_vote = store.payload_timeliness_vote[data.beacon_block_root]
    payload_data_availability_vote = store.payload_data_availability_vote[data.beacon_block_root]
    for ptc_index in ptc_indices:
        payload_timeliness_vote[ptc_index] = data.payload_present
        payload_data_availability_vote[ptc_index] = data.blob_data_available
```

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/fork-choice.md`, line 137](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/fork-choice.md#L137)

*[Modified in PQ:EIP8530]*

*Note*: A payload attestation message now always comes from the wire, so its
slot and signature are always checked. The signature is checked with
`xmss_verify`, since `IndexedPayloadAttestation` is deprecated.

```python
def on_payload_attestation_message(
    store: Store,
    ptc_message: PayloadAttestationMessage,
    # [Modified in PQ:EIP8530]
    # Removed `is_from_block`
) -> None:
    """
    Run ``on_payload_attestation_message`` upon receiving a new payload
    attestation message.
    """
    data = ptc_message.data

    assert data.beacon_block_root in store.block_states
    state = store.block_states[data.beacon_block_root]

    if data.slot != state.slot:
        return

    ptc_indices = []
    ptc = get_ptc(state, data.slot)
    for ptc_index, validator_index in enumerate(ptc):
        if validator_index == ptc_message.validator_index:
            ptc_indices.append(ptc_index)

    assert len(ptc_indices) > 0

    # [Modified in PQ:EIP8530]
    assert data.slot == get_current_slot(store)
    # [New in PQ:EIP8530]
    domain = get_domain(state, DOMAIN_PTC_ATTESTER, compute_epoch_at_slot(data.slot))
    signing_root = compute_signing_root(data, domain)
    pubkey = state.validators[ptc_message.validator_index].pubkey
    # [Modified in PQ:EIP8530]
    assert xmss_verify(pubkey, signing_root, ptc_message.signature)

    payload_timeliness_vote = store.payload_timeliness_vote[data.beacon_block_root]
    payload_data_availability_vote = store.payload_data_availability_vote[data.beacon_block_root]
    for ptc_index in ptc_indices:
        payload_timeliness_vote[ptc_index] = data.payload_present
        payload_data_availability_vote[ptc_index] = data.blob_data_available
```

</details>

## Helpers

### Modified `payload_timeliness`

> **Source:** [fast spec, lines 191–218](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/fork-choice.md#L191).

*[Modified in PQ]*

*Note*: The threshold is half the number of votes the block can receive, which
is the size of its payload timeliness committee. A block from before the upgrade
thus keeps the threshold of its larger committee.

```python
def payload_timeliness(store: Store, root: Root, timely: bool) -> bool:
    """
    Return whether the execution payload for the beacon block with root ``root``
    is considered ``timely`` (or not, when ``timely`` is ``False``), taking into
    consideration local availability and PTC votes.
    """
    # The beacon block root must be known
    assert root in store.payload_timeliness_vote

    # If the payload is not locally available, the payload
    # is not considered available regardless of the PTC vote
    if not is_payload_verified(store, root):
        return not timely

    votes = [bool(vote) for vote in store.payload_timeliness_vote[root] if vote is not None]
    # [Modified in PQ]
    return sum(vote == timely for vote in votes) > len(store.payload_timeliness_vote[root]) // 2
```

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/fork-choice.md`, line 225](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/fork-choice.md#L225)

*[Modified in PQ:EIP8530]*

*Note*: The threshold is half the number of votes the block can receive, which
is the size of its payload timeliness committee. A block from before the upgrade
thus keeps the threshold of its larger committee.

```python
def payload_timeliness(store: Store, root: Root, timely: bool) -> bool:
    """
    Return whether the execution payload for the beacon block with root ``root``
    is considered ``timely`` (or not, when ``timely`` is ``False``), taking into
    consideration local availability and PTC votes.
    """
    # The beacon block root must be known
    assert root in store.payload_timeliness_vote

    # If the payload is not locally available, the payload
    # is not considered available regardless of the PTC vote
    if not is_payload_verified(store, root):
        return not timely

    votes = [bool(vote) for vote in store.payload_timeliness_vote[root] if vote is not None]
    # [New in PQ:EIP8530]
    threshold = len(store.payload_timeliness_vote[root]) // 2
    # [Modified in PQ:EIP8530]
    return sum(vote == timely for vote in votes) > threshold
```

</details>

### Modified `payload_data_availability`

> **Source:** [fast spec, lines 219–247](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/fork-choice.md#L219).

*[Modified in PQ]*

*Note*: The threshold is derived as in `payload_timeliness`.

```python
def payload_data_availability(store: Store, root: Root, available: bool) -> bool:
    """
    Return whether the blob data for the beacon block with root ``root`` is
    considered ``available`` (or not, when ``available`` is ``False``), taking into
    consideration local availability and PTC votes.
    """
    # The beacon block root must be known
    assert root in store.payload_data_availability_vote

    # If the payload is not locally available, the blob data
    # is not considered available regardless of the PTC vote
    if not is_payload_verified(store, root):
        return not available

    votes = [bool(vote) for vote in store.payload_data_availability_vote[root] if vote is not None]
    # [Modified in PQ]
    return (
        sum(vote == available for vote in votes)
        > len(store.payload_data_availability_vote[root]) // 2
    )
```

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/fork-choice.md`, line 255](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/fork-choice.md#L255)

*[Modified in PQ:EIP8530]*

*Note*: The threshold is derived as in `payload_timeliness`.

```python
def payload_data_availability(store: Store, root: Root, available: bool) -> bool:
    """
    Return whether the blob data for the beacon block with root ``root`` is
    considered ``available`` (or not, when ``available`` is ``False``), taking into
    consideration local availability and PTC votes.
    """
    # The beacon block root must be known
    assert root in store.payload_data_availability_vote

    # If the payload is not locally available, the blob data
    # is not considered available regardless of the PTC vote
    if not is_payload_verified(store, root):
        return not available

    votes = [bool(vote) for vote in store.payload_data_availability_vote[root] if vote is not None]
    # [New in PQ:EIP8530]
    threshold = len(store.payload_data_availability_vote[root]) // 2
    # [Modified in PQ:EIP8530]
    return sum(vote == available for vote in votes) > threshold
```

</details>

### New `has_payload_vote_margin`

> **Source:** [fast spec, lines 248–261](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/fork-choice.md#L248).

*[New in PQ]*

```python
def has_payload_vote_margin(votes: Sequence[Boolean | None]) -> bool:
    """
    Return whether the votes in favor exceed those against by more than
    ``PROPOSER_SCORE_BOOST`` percent of ``votes``.
    """
    score = sum(1 if vote else -1 for vote in votes if vote is not None)
    return score > len(votes) * PROPOSER_SCORE_BOOST // 100
```

> **Review note:** No same-named effective unit appears in the regular-PQ comparison for `has_payload_vote_margin`. This does not rule out differently named machinery serving a related purpose.

### Modified `should_extend_payload`

> **Source:** [fast spec, lines 262–298](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/fork-choice.md#L262).

*[Modified in PQ]*

*Note*: Blocks no longer carry PTC votes, so a PTC member that sends "no" to the
next proposer and "yes" to others can make attesters overrule an honest proposer
that built on the empty payload. When the proposer boost block builds on the
beacon block `root` and chooses *empty*, the PTC view therefore overrules it
only if, on top of a majority, the votes in favor exceed those against by
`PROPOSER_SCORE_BOOST` percent of the vote list. An attacker needs more than
half that many equivocating members to overrule an honest proposer. In turn, a
proposer with at least `(100 - PROPOSER_SCORE_BOOST) / 2` percent of the
committee can orphan a timely payload, where it needed half before.

```python
def should_extend_payload(store: Store, root: Root) -> bool:
    assert store.blocks[root].slot + 1 == get_current_slot(store)
    if not is_payload_verified(store, root):
        return False
    proposer_root = store.proposer_boost_root
    payload_is_timely = (
        payload_timeliness(store, root, timely=True)
        # [New in PQ]
        and has_payload_vote_margin(store.payload_timeliness_vote[root])
    )
    payload_data_is_available = (
        payload_data_availability(store, root, available=True)
        # [New in PQ]
        and has_payload_vote_margin(store.payload_data_availability_vote[root])
    )
    return (
        (payload_is_timely and payload_data_is_available)
        or proposer_root == Root()
        or store.blocks[proposer_root].parent_root != root
        or is_parent_node_full(store, store.blocks[proposer_root])
    )
```

<details>
<summary>Regular PQ counterpart (inherited from gloas)</summary>

[Source: `specs/gloas/fork-choice.md`, line 488](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/gloas/fork-choice.md#L488)

*Note*: This function decides whether to extend an available payload
corresponding to the beacon block `root` from the previous slot. It extends the
payload when the PTC view supports both payload timeliness and data
availability. Otherwise, it still extends unless the proposer boost block builds
on the beacon block `root` and chooses *empty*.

```python
def should_extend_payload(store: Store, root: Root) -> bool:
    assert store.blocks[root].slot + 1 == get_current_slot(store)
    if not is_payload_verified(store, root):
        return False
    proposer_root = store.proposer_boost_root
    payload_is_timely = payload_timeliness(store, root, timely=True)
    payload_data_is_available = payload_data_availability(store, root, available=True)
    return (
        (payload_is_timely and payload_data_is_available)
        or proposer_root == Root()
        or store.blocks[proposer_root].parent_root != root
        or is_parent_node_full(store, store.blocks[proposer_root])
    )
```

</details>

---

**Scope of this reading view — editorial.** Unselected sections are omitted, including common machinery and some representation/integration changes. This is not an exhaustive semantic diff or an amended normative spec. The pinned originals remain authoritative.

<details>
<summary>Sections omitted from this file</summary>

- Modified `on_block`
- Modified `get_forkchoice_store`

</details>
