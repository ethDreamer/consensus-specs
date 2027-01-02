# YeetBLS -- Fork Logic

*Note*: This document is a work-in-progress for researchers and implementers.

<!-- mdformat-toc start --slug=github --no-anchors --maxlevel=6 --minlevel=2 -->

- [Introduction](#introduction)
- [Configs](#configs)
- [Helpers](#helpers)
  - [New `migrate_legacy_withdrawals`](#new-migrate_legacy_withdrawals)
- [Fork to YeetBLS](#fork-to-yeetbls)
  - [Fork trigger](#fork-trigger)
  - [Upgrading the state](#upgrading-the-state)

<!-- mdformat-toc end -->

## Introduction

The upgrade assigns each remaining BLS withdrawal credential a deterministic
[claim contract address](recovery.md). It changes where the ordinary withdrawal
sweep sends funds. The upgrade itself transfers no ETH.

## Configs

Both values are provisional. Before scheduling activation, the network MUST pin
the recovery parameters and verify the factory deployment as described in
[recovery.md](recovery.md).

| Name                   | Value                                 |
| ---------------------- | ------------------------------------- |
| `YEETBLS_FORK_VERSION` | `Version("0x0a000000")`               |
| `YEETBLS_FORK_EPOCH`   | `Epoch(18446744073709551615)` **TBD** |

## Helpers

### New `migrate_legacy_withdrawals`

The Izar snapshot includes validators that have since assigned an execution
address. Only snapshot entries that still satisfy Izar's version and unset
address checks are eligible. In particular, an unset address alone does not
establish ownership by a BLS withdrawal key.

The snapshot is sparse. Use the index in each entry to locate the validator.
Derive the address from the credential alone. Eligible validators sharing a
credential receive the same address, even if a balance is currently zero or a
withdrawal is delayed. The sweep continues to process each validator separately.

```python
def migrate_legacy_withdrawals(pre: izar.BeaconState, post: BeaconState) -> None:
    for entry in pre.legacy_withdrawal_credentials:
        validator = post.validators[entry.validator_index]
        if (
            validator.version != BLS_VALIDATOR_VERSION
            or validator.execution_address != ExecutionAddress()
        ):
            continue

        address = compute_legacy_claim_address(entry.withdrawal_credentials)
        assert address != ExecutionAddress()
        validator.execution_address = address
        validator.version = ETH1_VALIDATOR_VERSION
```

## Fork to YeetBLS

### Fork trigger

At the first slot of `YEETBLS_FORK_EPOCH`, apply `upgrade_to_yeetbls` after
advancing the Izar state to that slot and before processing any YeetBLS block.
The upgrade also runs if the first slot is skipped.

### Upgrading the state

Keep the balances, exit and withdrawable epochs, withdrawal cursors and
`payload_expected_withdrawals` unchanged. This preserves any withdrawals already
deducted under Izar that are awaiting an execution payload. The migration uses
only the pre-state and fixed network parameters. It makes no execution-layer
queries.

```python
def upgrade_to_yeetbls(pre: izar.BeaconState) -> BeaconState:
    assert_recovery_config()
    pre = pre.copy()
    epoch = izar.get_current_epoch(pre)
    post = BeaconState(
        genesis_time=pre.genesis_time,
        genesis_validators_root=pre.genesis_validators_root,
        slot=pre.slot,
        fork=Fork(
            previous_version=pre.fork.current_version,
            # [Modified in YeetBLS]
            current_version=YEETBLS_FORK_VERSION,
            epoch=epoch,
        ),
        latest_block_header=pre.latest_block_header,
        block_roots=pre.block_roots,
        state_roots=pre.state_roots,
        historical_roots=pre.historical_roots,
        validators=pre.validators,
        balances=pre.balances,
        randao_mixes=pre.randao_mixes,
        slashings=pre.slashings,
        previous_epoch_participation=pre.previous_epoch_participation,
        current_epoch_participation=pre.current_epoch_participation,
        justification_bits=pre.justification_bits,
        previous_justified_checkpoint=pre.previous_justified_checkpoint,
        current_justified_checkpoint=pre.current_justified_checkpoint,
        finalized_checkpoint=pre.finalized_checkpoint,
        inactivity_scores=pre.inactivity_scores,
        latest_block_hash=pre.latest_block_hash,
        next_withdrawal_index=pre.next_withdrawal_index,
        next_withdrawal_validator_index=pre.next_withdrawal_validator_index,
        historical_summaries=pre.historical_summaries,
        deposit_balance_to_consume=pre.deposit_balance_to_consume,
        exit_balance_to_consume=pre.exit_balance_to_consume,
        earliest_exit_epoch=pre.earliest_exit_epoch,
        consolidation_balance_to_consume=pre.consolidation_balance_to_consume,
        earliest_consolidation_epoch=pre.earliest_consolidation_epoch,
        pending_partial_withdrawals=pre.pending_partial_withdrawals,
        pending_consolidations=pre.pending_consolidations,
        proposer_lookahead=pre.proposer_lookahead,
        builders=pre.builders,
        next_withdrawal_builder_index=pre.next_withdrawal_builder_index,
        execution_payload_availability=pre.execution_payload_availability,
        builder_pending_payments=pre.builder_pending_payments,
        builder_pending_withdrawals=pre.builder_pending_withdrawals,
        latest_execution_payload_bid=pre.latest_execution_payload_bid,
        payload_expected_withdrawals=pre.payload_expected_withdrawals,
        ptc_window=pre.ptc_window,
        attesting_sets=pre.attesting_sets,
        core_entry_balance=pre.core_entry_balance,
        pending_validator_deposits=pre.pending_validator_deposits,
        # [Modified in YeetBLS]
        # Removed `legacy_withdrawal_credentials`
    )

    migrate_legacy_withdrawals(pre, post)
    return post
```
