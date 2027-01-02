# YeetBLS -- Validator Guide

*Note*: This document is a work-in-progress for researchers and implementers.

<!-- mdformat-toc start --slug=github --no-anchors --maxlevel=6 --minlevel=2 -->

- [Block proposal](#block-proposal)
- [Legacy withdrawals](#legacy-withdrawals)

<!-- mdformat-toc end -->

## Block proposal

Follow the [Izar validator guide](../izar/validator.md) with one change.
Starting at `YEETBLS_FORK_EPOCH`, omit `bls_to_execution_changes` from the block
body, including when the operation pool contains changes signed before the fork.
The execution payload still uses the withdrawals required by the beacon state.

## Legacy withdrawals

An address change included in the canonical chain before the upgrade keeps its
destination, even if the funds have yet to be swept. A signature or gossip
message alone does not assign a destination.

The [upgrade](fork.md) assigns the same claim address to all remaining
validators with the same withdrawal credential. The withdrawal sweep can credit
this address before the claim contract is deployed. The withdrawal key holder
authorizes one permanent destination for all these validators through the
[recovery contract](recovery.md). Choose an address that can receive ETH now and
in the future. No further consensus-layer operation is required.
