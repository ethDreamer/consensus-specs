# Fast PQ vs regular PQ — a Markdown reading guide

This view lets you read the **fast-path-specific machinery in the spec's original Markdown**, rather than reviewing extracted `.py` files. It selects relevant fast-spec sections, preserves their prose, tables, code and order, and puts the regular-PQ counterpart behind a collapsed panel where it can be matched.

**Start with [Fork logic](fork.md#introduction), then [the active-set explanation](beacon-chain.md#introduction).** Those explain what the cap/reserve design is trying to do before you read individual helpers.

| Read | What it explains |
|---|---|
| [fork.md](fork.md) | Selecting the largest registered validators, preserving the reserve, epoch-field markers, pending deposits and proposer lookahead at the fork. |
| [beacon-chain.md](beacon-chain.md) | Cap/reserve predicates, frozen upward effective balance, seat replacement/refill, reserve rewards, deposits/exits, concatenated signatures and the block signature budget. |
| [validator.md](validator.md) | Recomputing duties, running reserve validators, depositing into a seat, packing single attestations, and prioritizing votes after missed slots. |
| [p2p-interface.md](p2p-interface.md) | Removal of aggregate gossip, individual-attestation validation, block/slashing signature limits, and selected topic rules. |
| [fork-choice.md](fork-choice.md) | Per-block PTC majority thresholds and the extra vote margin for overruling an empty-payload proposer-boost choice. |

## Suggested path through the state machine

1. [Fork introduction](fork.md#introduction): who stays active and who becomes reserve.
2. [Predicates](beacon-chain.md#predicates): replaced, reserve, seated and refill-candidate states.
3. [State mutators](beacon-chain.md#beacon-state-mutators): reserve exit and scheduling a replacement.
4. [Epoch processing](beacon-chain.md#epoch-processing): reserve rewards, vacant-seat refill and pending deposits.
5. [Validator assignments](validator.md#validator-assignments): what clients must do around these transitions.
6. [Attestations](validator.md#attestations): what a proposer packs and how the source handles vote priorities.

## How to distinguish review commentary from specification text

- Each page starts with an **editorial review guide**. It is not a new protocol rule.
- Below the divider, the original selected sections are reproduced, with source links. Editorial annotations are labeled **Review note** or **Source**.
- The spec's own **New/Modified in PQ** labels describe changes from its parent fork. They do **not** mean every line differs from regular PQ.
- Common sections are omitted, but common context *inside* a changed section is retained so the section remains readable. For example, a changed container is shown whole.
- Collapsed regular-PQ counterparts may come from an inherited earlier fork. A missing same-named counterpart is not proof that regular PQ has no related behavior.
- All relative source links are rewritten to pinned originals. Python code and source prose are otherwise preserved; only the beacon-chain introduction is narrowed to four complete source topic paragraphs.
- This is a curated reading aid, **not an exhaustive semantic diff, new normative spec, or runnable patch**. Some lower-level key-storage, builder and integration differences are left in the original comparison rather than crowding this reading path.

## Parameter differences to keep in view

| Parameter or design point | Regular PQ at the pinned tip | Fast path at the pinned tip |
|---|---|---|
| `MAX_ACTIVE_VALIDATORS` | No top-N cap parameter | 16,384 |
| `RESERVE_REWARD_QUOTIENT` | No reserve-reward parameter | 10; source describes reserve reward as nine tenths of the corresponding attestation reward |
| Attestation representation | Aggregate proof machinery | Concatenated individual XMSS signatures |
| `MAX_ATTESTATION_SIGNATURES_PER_BLOCK` | No raw-signature budget of this name | 1,024, including attester-slashing signatures |
| Mainnet `PTC_SIZE_PQ` | 32 | 128 |

The PTC difference is preserved as it exists in these source commits. The earlier bandwidth projection used a **32-member scenario assumption**, not this fast tip's literal 128-member preset. See [the fast preset](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/presets/mainnet/pq.yaml) and [regular preset](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/presets/mainnet/pq.yaml).

## Pinned source versions

- Fast: [`pq-fast/gloas-min` at `01c5c894`](https://github.com/ethlabs-org/consensus-specs/tree/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq).
- Regular PQ-Gasper: [`pq` at `780d3d1f`](https://github.com/ethereum/consensus-specs/tree/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq).

These are deliberately pinned snapshots; branch tips may move. The Python comparison and complete direct diff remain available in the parent `fast-path-review` folder. The Markdown edition does not replace that broader inventory.
