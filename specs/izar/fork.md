# Izar -- Fork Logic

*Note*: This document is a work-in-progress for researchers and implementers.

<!-- mdformat-toc start --slug=github --no-anchors --maxlevel=6 --minlevel=2 -->

- [Introduction](#introduction)
- [Configs](#configs)
- [Helpers](#helpers)
  - [New `remove_unfinalized_pq_registrations`](#new-remove_unfinalized_pq_registrations)
  - [New `apply_pending_consolidations`](#new-apply_pending_consolidations)
  - [New `compute_sweep_thresholds`](#new-compute_sweep_thresholds)
  - [New `get_pq_consolidations`](#new-get_pq_consolidations)
  - [New `apply_pq_consolidations`](#new-apply_pq_consolidations)
  - [New `update_target_effective_balances`](#new-update_target_effective_balances)
  - [New `get_validator_pq_registrations`](#new-get_validator_pq_registrations)
  - [New `get_builder_pq_registrations`](#new-get_builder_pq_registrations)
  - [New `get_upgrade_sweep_threshold`](#new-get_upgrade_sweep_threshold)
  - [New `compute_validators`](#new-compute_validators)
  - [New `compute_builders`](#new-compute_builders)
  - [New `compute_pending_deposits`](#new-compute_pending_deposits)
  - [New `compute_builder_pending_withdrawals`](#new-compute_builder_pending_withdrawals)
  - [New `compute_builder_pending_payments`](#new-compute_builder_pending_payments)
- [Fork to Izar](#fork-to-izar)
  - [Fork trigger](#fork-trigger)
  - [Upgrading the state](#upgrading-the-state)

<!-- mdformat-toc end -->

## Introduction

This document describes the process of the Izar upgrade.

## Configs

Warning: this configuration is not definitive.

| Name                | Value                                 |
| ------------------- | ------------------------------------- |
| `IZAR_FORK_VERSION` | `Version("0x09000000")`               |
| `IZAR_FORK_EPOCH`   | `Epoch(18446744073709551615)` **TBD** |

## Helpers

### New `remove_unfinalized_pq_registrations`

*[New in Izar:EIP8530]*

*Note*: A registration counts only once finalized, as a pending deposit is
processed only once finalized. Branches that agree on finality then give each
validator or builder the same key, or the derived key on one of them, never two
keys anyone can sign with. A registration last written after the finalized slot
is dropped, even if an earlier version of it was finalized. So a registration
must be written by the first slot of epoch `IZAR_FORK_EPOCH - 2`, or earlier if
finality lags.

```python
def remove_unfinalized_pq_registrations(pre: heze.BeaconState) -> None:
    """
    Remove every validator and builder registration last written after the
    finalized slot of ``pre``.
    """
    finalized_slot = compute_start_slot_at_epoch(pre.finalized_checkpoint.epoch)
    pre.validator_pq_registrations = heze.ValidatorPQRegistrations(
        data=[
            registration
            for registration in pre.validator_pq_registrations
            if registration.slot <= finalized_slot
        ]
    )
    pre.builder_pq_registrations = heze.BuilderPQRegistrations(
        data=[
            registration
            for registration in pre.builder_pq_registrations
            if registration.slot <= finalized_slot
        ]
    )
```

### New `apply_pending_consolidations`

*[New in Izar:EIP8148:EIP8530:EIP8561]*

*Note*: The source of a pending consolidation has no registration, so it exits
at the upgrade. Apply pending consolidations in queue order after PQ
consolidations, without waiting for the sources' withdrawable epochs. Keep an
entry if its source is slashed or its target has no registration for itself.
Remove every other entry, even if the target is already full. The churn already
consumed is not released.

```python
def apply_pending_consolidations(
    pre: heze.BeaconState, sweep_thresholds: dict[ValidatorIndex, Gwei]
) -> set[ValidatorIndex]:
    """
    Apply eligible pending consolidations and return the targets to update.
    """
    remaining = heze.PendingConsolidations()
    targets: set[ValidatorIndex] = set()
    for pending in pre.pending_consolidations:
        source, target = pending.source_index, pending.target_index
        validator = pre.validators[source]
        if validator.slashed or target not in sweep_thresholds:
            remaining.append(pending)
            continue
        if pre.balances[target] >= sweep_thresholds[target]:
            continue
        amount = min(pre.balances[source], sweep_thresholds[target] - pre.balances[target])
        heze.decrease_balance(pre, source, amount)
        heze.increase_balance(pre, target, amount)
        balance = pre.balances[source]
        floored_balance = balance - balance % EFFECTIVE_BALANCE_INCREMENT
        validator.effective_balance = min(validator.effective_balance, floored_balance)
        targets.add(target)
    pre.pending_consolidations = remaining
    return targets
```

### New `compute_sweep_thresholds`

*[New in Izar:EIP8148:EIP8530:EIP8561]*

```python
def compute_sweep_thresholds(pre: heze.BeaconState) -> dict[ValidatorIndex, Gwei]:
    """
    Fix each self-registered validator's sweep threshold before updating effective balances.
    """
    return {
        registration.validator_index: get_upgrade_sweep_threshold(pre, registration)
        for registration in get_validator_pq_registrations(pre)
    }
```

### New `get_pq_consolidations`

*[New in Izar:EIP8530]*

*Note*: A consolidation via PQ registration is ignored if its source has not
activated, so that balance that was never active cannot skip the activation
delay. The source is then unregistered.

```python
def get_pq_consolidations(
    pre: heze.BeaconState, registered: set[ValidatorIndex]
) -> Sequence[tuple[ValidatorIndex, ValidatorIndex]]:
    """
    Return PQ consolidations from activated sources into validators registered
    for themselves, ordered by the slot of the latest write and then by source index.
    """
    epoch = heze.get_current_epoch(pre)
    registrations = sorted(
        pre.validator_pq_registrations,
        key=lambda registration: (registration.slot, registration.validator_index),
    )
    consolidations: list[tuple[ValidatorIndex, ValidatorIndex]] = []
    for registration in registrations:
        if registration.target_index == registration.validator_index:
            continue
        if registration.target_index not in registered:
            continue
        if pre.validators[registration.validator_index].activation_epoch > epoch:
            continue
        consolidations.append((
            registration.validator_index,
            registration.target_index,
        ))
    return consolidations
```

### New `apply_pq_consolidations`

*[New in Izar:EIP8148:EIP8530:EIP8561]*

*Note*: PQ consolidations consume no churn. They run first, ordered by the slot
of their latest write, since Heze reorders `validator_pq_registrations` when it
removes one. Both passes transfer as much of the source's balance as fits under
the target's sweep threshold. The sweep withdraws the rest as for any
unregistered validator.

*Note*: Heze ensures that a validator that registered a consolidation is not the
source of a pending consolidation, and that a target still registered for itself
is active. A pending deposit for a consolidated source stays on the source to be
withdrawn by the sweep, and its pending partial withdrawals are not processed,
since it has exited.

```python
def apply_pq_consolidations(
    pre: heze.BeaconState, sweep_thresholds: dict[ValidatorIndex, Gwei]
) -> set[ValidatorIndex]:
    """
    Apply PQ consolidations up to each target's sweep threshold and return the targets.
    """
    targets: set[ValidatorIndex] = set()
    for source, target in get_pq_consolidations(pre, set(sweep_thresholds)):
        if pre.balances[target] >= sweep_thresholds[target]:
            continue
        amount = min(pre.balances[source], sweep_thresholds[target] - pre.balances[target])
        heze.decrease_balance(pre, source, amount)
        heze.increase_balance(pre, target, amount)
        validator = pre.validators[source]
        balance = pre.balances[source]
        floored_balance = balance - balance % EFFECTIVE_BALANCE_INCREMENT
        validator.effective_balance = min(validator.effective_balance, floored_balance)
        targets.add(target)
    return targets
```

### New `update_target_effective_balances`

*[New in Izar:EIP8148:EIP8530:EIP8561]*

*Note*: Defer updating targets until both passes finish. Sweep thresholds are
fixed before either pass, so receiving a consolidation cannot raise a
validator's sweep threshold.

```python
def update_target_effective_balances(
    validators: heze.Validators, balances: Balances, targets: set[ValidatorIndex]
) -> None:
    for target in sorted(targets):
        validator = validators[target]
        balance = balances[target]
        floored_balance = balance - balance % EFFECTIVE_BALANCE_INCREMENT
        validator.effective_balance = floored_balance
```

### New `get_validator_pq_registrations`

*[New in Izar:EIP8530]*

*Note*: Anyone can compute the key derived from a validator's BLS public key, so
a registration of it is ignored. Otherwise, two validators could share the same
XMSS public key.

```python
def get_validator_pq_registrations(
    pre: heze.BeaconState,
) -> Sequence[heze.ValidatorPQRegistration]:
    """
    Return the registrations of validators for themselves, except those whose
    XMSS public key is derived from the BLS public key of a validator.
    """
    legacy_pubkeys = [compute_legacy_xmss_pubkey(validator.pubkey) for validator in pre.validators]
    return [
        registration
        for registration in pre.validator_pq_registrations
        if registration.target_index == registration.validator_index
        and XMSSPubkey(registration.pq_data[:40]) not in legacy_pubkeys
    ]
```

### New `get_builder_pq_registrations`

*[New in Izar:EIP8530]*

```python
def get_builder_pq_registrations(
    pre: heze.BeaconState,
) -> Sequence[heze.BuilderPQRegistration]:
    """
    Return the builder registrations, except those whose XMSS public key is
    derived from the BLS public key of a builder.
    """
    legacy_pubkeys = [compute_legacy_xmss_pubkey(builder.pubkey) for builder in pre.builders]
    return [
        registration
        for registration in pre.builder_pq_registrations
        if XMSSPubkey(registration.pq_data) not in legacy_pubkeys
    ]
```

### New `get_upgrade_sweep_threshold`

*[New in Izar:EIP8148:EIP8561]*

*Note*: A sweep threshold below the effective balance is raised to it, so that a
registration cannot be used to withdraw counted stake without consuming churn.

```python
def get_upgrade_sweep_threshold(
    pre: heze.BeaconState, registration: heze.ValidatorPQRegistration
) -> Gwei:
    """
    Return the sweep threshold for the validator of ``registration``: the one
    it registered, or its maximum effective balance when that is out of range,
    raised to its effective balance when below it.
    """
    validator = pre.validators[registration.validator_index]
    sweep_threshold = Gwei(registration.sweep_threshold) * EFFECTIVE_BALANCE_INCREMENT
    if sweep_threshold < MIN_ACTIVATION_BALANCE or sweep_threshold > MAX_EFFECTIVE_BALANCE_IZAR:
        sweep_threshold = heze.get_max_effective_balance(validator)
    return max(sweep_threshold, validator.effective_balance)
```

### New `compute_validators`

*[New in Izar:EIP8148:EIP8530]*

*Note*: A slashed validator without a PQ registration keeps its withdrawable
epoch, so `process_slashings` still applies its penalty.

*Note*: A validator with BLS withdrawal credentials cannot hold a PQ
registration, so it is exited. It gets no execution address, and its credentials
can no longer be changed, so its balance is locked. To avoid this, it must
change its credentials before the upgrade, early enough to then register, see
`remove_unfinalized_pq_registrations`.

```python
def compute_validators(
    pre: heze.BeaconState, sweep_thresholds: dict[ValidatorIndex, Gwei]
) -> Validators:
    """
    Return the validators with their XMSS public keys, VRF roots, execution
    addresses and maximum effective balances, taking those of registered
    validators from ``sweep_thresholds``. An unregistered validator gets keys
    derived from its BLS public key and is exited.
    """
    epoch = heze.get_current_epoch(pre)
    registered = {
        registration.validator_index: registration
        for registration in get_validator_pq_registrations(pre)
    }
    validators = Validators()
    for index, validator in enumerate(pre.validators):
        if ValidatorIndex(index) in registered:
            registration = registered[ValidatorIndex(index)]
            pubkey = XMSSPubkey(registration.pq_data[:40])
            vrf_root = VRFRoot(registration.pq_data[40:])
            sweep_threshold = sweep_thresholds[ValidatorIndex(index)]
            exit_epoch = validator.exit_epoch
            withdrawable_epoch = validator.withdrawable_epoch
        else:
            pubkey = compute_legacy_xmss_pubkey(validator.pubkey)
            vrf_root = compute_legacy_vrf_root(validator.pubkey)
            sweep_threshold = heze.get_max_effective_balance(validator)
            exit_epoch = min(validator.exit_epoch, epoch)
            if validator.slashed:
                withdrawable_epoch = validator.withdrawable_epoch
            else:
                withdrawable_epoch = min(
                    validator.withdrawable_epoch,
                    Epoch(epoch + UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY),
                )
        if heze.has_execution_withdrawal_credential(validator):
            execution_address = ExecutionAddress(validator.withdrawal_credentials[12:])
        else:
            execution_address = ExecutionAddress()
        validators.append(
            Validator(
                version=Uint8(0),
                pubkey=pubkey,
                vrf_root=vrf_root,
                execution_address=execution_address,
                max_effective_balance=sweep_threshold,
                effective_balance=validator.effective_balance,
                slashed=validator.slashed,
                activation_eligibility_epoch=validator.activation_eligibility_epoch,
                activation_epoch=validator.activation_epoch,
                exit_epoch=exit_epoch,
                withdrawable_epoch=withdrawable_epoch,
            )
        )
    return validators
```

### New `compute_builders`

*[New in Izar:EIP8530]*

```python
def compute_builders(pre: heze.BeaconState) -> Builders:
    """
    Return the builders with their XMSS public keys. An unregistered builder
    gets a key derived from its BLS public key and is exited.
    """
    epoch = heze.get_current_epoch(pre)
    registered = {
        registration.builder_pubkey: registration.pq_data
        for registration in get_builder_pq_registrations(pre)
    }
    builders = Builders()
    for builder in pre.builders:
        if builder.pubkey in registered:
            pubkey = XMSSPubkey(registered[builder.pubkey])
            withdrawable_epoch = builder.withdrawable_epoch
        else:
            pubkey = compute_legacy_xmss_pubkey(builder.pubkey)
            withdrawable_epoch = min(builder.withdrawable_epoch, epoch)
        builders.append(
            Builder(
                pubkey=pubkey,
                version=builder.version,
                execution_address=builder.execution_address,
                balance=builder.balance,
                deposit_epoch=builder.deposit_epoch,
                withdrawable_epoch=withdrawable_epoch,
            )
        )
    return builders
```

### New `compute_pending_deposits`

*[New in Izar:EIP8530]*

*Note*: A pending deposit for a validator that does not exist yet keeps its BLS
public key. The validator it creates after the upgrade is exited at once, so the
deposit is refunded to the execution address of its withdrawal credentials. A
deposit with BLS withdrawal credentials creates no validator and is not
refunded. One that names an XMSS public key is not valid before the upgrade and
is removed, as it could otherwise create the validator that a deposit behind it
is refunded through.

```python
def compute_pending_deposits(pre: heze.BeaconState, validators: Validators) -> PendingDeposits:
    """
    Return the pending deposits, with those for existing validators updated to
    their XMSS public keys and the others that name an XMSS public key removed.
    """
    validator_pubkeys = [validator.pubkey for validator in pre.validators]
    pending_deposits = PendingDeposits()
    for deposit in pre.pending_deposits:
        if deposit.pubkey in validator_pubkeys:
            validator = validators[validator_pubkeys.index(deposit.pubkey)]
            pubkey = Bytes48(XMSS_DEPOSIT_PREFIX + validator.pubkey)
        elif is_legacy_pubkey(deposit.pubkey):
            pubkey = deposit.pubkey
        else:
            continue
        pending_deposits.append(
            PendingDeposit(
                pubkey=pubkey,
                withdrawal_credentials=deposit.withdrawal_credentials,
                amount=deposit.amount,
                signature=deposit.signature,
                slot=deposit.slot,
            )
        )
    return pending_deposits
```

### New `compute_builder_pending_withdrawals`

*[New in Izar:EIP8530]*

```python
def compute_builder_pending_withdrawals(
    pre: heze.BeaconState,
) -> BuilderPendingWithdrawals:
    """
    Return the builder pending withdrawals, with the pending payments of
    unregistered builders that reached the quorum appended.
    """
    builder_pubkeys = [
        registration.builder_pubkey for registration in get_builder_pq_registrations(pre)
    ]
    quorum = heze.get_builder_payment_quorum_threshold(pre)
    withdrawals = pre.builder_pending_withdrawals.copy()
    for payment in pre.builder_pending_payments:
        if payment.withdrawal.amount == 0:
            continue
        builder = pre.builders[payment.withdrawal.builder_index]
        if builder.pubkey not in builder_pubkeys and payment.weight >= quorum:
            withdrawals.append(payment.withdrawal)
    return withdrawals
```

### New `compute_builder_pending_payments`

*[New in Izar:EIP8530]*

```python
def compute_builder_pending_payments(pre: heze.BeaconState) -> BuilderPendingPayments:
    """
    Return the builder pending payments, with those of unregistered builders
    cleared.
    """
    builder_pubkeys = [
        registration.builder_pubkey for registration in get_builder_pq_registrations(pre)
    ]
    payments = []
    for payment in pre.builder_pending_payments:
        if payment.withdrawal.amount == 0:
            payments.append(payment)
            continue
        builder = pre.builders[payment.withdrawal.builder_index]
        if builder.pubkey not in builder_pubkeys:
            payments.append(BuilderPendingPayment.empty())
        else:
            payments.append(payment)
    return BuilderPendingPayments(data=payments)
```

## Fork to Izar

### Fork trigger

The fork is triggered at epoch `IZAR_FORK_EPOCH`.

### Upgrading the state

If `state.slot % SLOTS_PER_EPOCH == 0` and
`compute_epoch_at_slot(state.slot) == IZAR_FORK_EPOCH`, an irregular state
change is made to upgrade to Izar.

*Note*: `latest_execution_payload_bid` keeps its `execution_requests_root`,
which may commit to the Heze `ExecutionRequests` type, whose root differs from
that of the upgraded type even for identical content. The upgrade cannot
recompute it because the state stores only the commitment.

*Note*: The proposers and the payload timeliness committees of the upgrade epoch
and the next are drawn again from the upgraded state, since those drawn before
the upgrade can include validators that it exits, which cannot sign. Each
committee of the epoch before the upgrade keeps its first `PTC_SIZE_IZAR`
members, which are the members that the Heze `compute_ptc` selects for the
smaller committee, assuming `PTC_SIZE_IZAR <= PTC_SIZE`.

```python
def upgrade_to_izar(pre: heze.BeaconState) -> BeaconState:
    epoch = heze.get_current_epoch(pre)
    # [New in Izar:EIP8530]
    remove_unfinalized_pq_registrations(pre)

    # [New in Izar:EIP8148:EIP8530:EIP8561]
    thresholds = compute_sweep_thresholds(pre)
    pq_targets = apply_pq_consolidations(pre, thresholds)
    pending_targets = apply_pending_consolidations(pre, thresholds)

    # [New in Izar:EIP8148:EIP8530:EIP8561]
    update_target_effective_balances(pre.validators, pre.balances, pending_targets | pq_targets)
    # [New in Izar:EIP8148:EIP8530]
    validators = compute_validators(pre, thresholds)
    # [New in Izar:EIP8530]
    builder_withdrawals = compute_builder_pending_withdrawals(pre)

    post = BeaconState(
        genesis_time=pre.genesis_time,
        genesis_validators_root=pre.genesis_validators_root,
        slot=pre.slot,
        fork=Fork(
            previous_version=pre.fork.current_version,
            # [Modified in Izar]
            current_version=IZAR_FORK_VERSION,
            epoch=epoch,
        ),
        latest_block_header=pre.latest_block_header,
        block_roots=pre.block_roots,
        state_roots=pre.state_roots,
        historical_roots=pre.historical_roots,
        # [Modified in Izar:EIP8530]
        validators=validators,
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
        # [Modified in Izar:EIP8390]
        # Removed `current_sync_committee`
        # [Modified in Izar:EIP8390]
        # Removed `next_sync_committee`
        latest_block_hash=pre.latest_block_hash,
        next_withdrawal_index=pre.next_withdrawal_index,
        next_withdrawal_validator_index=pre.next_withdrawal_validator_index,
        historical_summaries=pre.historical_summaries,
        deposit_balance_to_consume=pre.deposit_balance_to_consume,
        exit_balance_to_consume=pre.exit_balance_to_consume,
        earliest_exit_epoch=pre.earliest_exit_epoch,
        consolidation_balance_to_consume=pre.consolidation_balance_to_consume,
        earliest_consolidation_epoch=pre.earliest_consolidation_epoch,
        # [Modified in Izar:EIP8530]
        pending_deposits=compute_pending_deposits(pre, validators),
        pending_partial_withdrawals=pre.pending_partial_withdrawals,
        pending_consolidations=pre.pending_consolidations,
        # [Modified in Izar:EIP8530]
        proposer_lookahead=ProposerLookahead(),
        # [Modified in Izar:EIP8530]
        builders=compute_builders(pre),
        next_withdrawal_builder_index=pre.next_withdrawal_builder_index,
        execution_payload_availability=pre.execution_payload_availability,
        # [Modified in Izar:EIP8530]
        builder_pending_payments=compute_builder_pending_payments(pre),
        # [Modified in Izar:EIP8530]
        builder_pending_withdrawals=builder_withdrawals,
        latest_execution_payload_bid=pre.latest_execution_payload_bid,
        payload_expected_withdrawals=pre.payload_expected_withdrawals,
        # [Modified in Izar]
        ptc_window=PayloadTimelinessCommitteeWindow(
            data=[PayloadTimelinessCommittee(data=ptc[:PTC_SIZE_IZAR]) for ptc in pre.ptc_window]
        ),
        # [Modified in Izar:EIP8530]
        # Removed `validator_pq_registrations`
        # [Modified in Izar:EIP8530]
        # Removed `builder_pq_registrations`
        # [New in Izar:EIP8205]
        validator_preregistrations=ValidatorPreregistrations(),
        # [New in Izar:EIP8205]
        builder_preregistrations=BuilderPreregistrations(),
    )

    # [New in Izar:EIP8530]
    lookahead: list[ValidatorIndex] = []
    for i in range(MIN_SEED_LOOKAHEAD + 1):
        lookahead.extend(get_beacon_proposer_indices(post, Epoch(epoch + i)))
    post.proposer_lookahead = ProposerLookahead(data=lookahead)

    # [New in Izar:EIP8530]
    for offset in range(SLOTS_PER_EPOCH, len(post.ptc_window)):
        slot = Slot(compute_start_slot_at_epoch(epoch) + offset - SLOTS_PER_EPOCH)
        post.ptc_window[offset] = compute_ptc(post, slot)

    return post
```
