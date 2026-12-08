# fork.md — fast-path reading view

[Reading guide](README.md) · [Pinned fast original](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/fork.md) · [Pinned regular-PQ original](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/fork.md)

**Review guide — editorial, not specification text.** Start here. The fork creates the capped signing set and the reserve, assigns epoch-field markers, and rebuilds proposer lookahead. The source introduction explains the registered/unregistered cases and pending-deposit treatment before the code. Some shared key-migration context is intentionally retained so those cases make sense.

The distinctive change is the selection of the largest registered active validators and preservation of others in reserve, rather than merely converting every validator's signing representation. The full-PQ counterpart of each selected section is available in a collapsed panel.

> **Reading convention:** Below the divider, headings, prose, tables and code are source excerpts. “Review note” and “Source” annotations are editorial. Original `[New in PQ]` / `[Modified in PQ]` labels refer to the source’s parent fork, **not** necessarily to a difference from regular PQ. Shared sections are omitted, but shared context within a selected section is retained. Relative links point to pinned originals.

---

## Introduction

> **Source:** [fast spec, lines 17–74](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/fork.md#L17).

This document describes the process of the PQ upgrade.

Validators and builders registered their XMSS public keys in Heze. Those
registrations stay in the state, and from the upgrade on every validator and
builder signature is verified against the registered key. Validators and
builders keep their indices and their BLS public keys, which name them in
execution layer requests.

A validator that did not register has no key to sign with. It is exited at the
upgrade and becomes withdrawable `UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY`
epochs later, unless it was already due to become withdrawable sooner, or it
joins the reserve as described below. A slashed validator keeps its withdrawable
epoch, so `process_slashings` still applies its slashing penalty before the
sweep. A validator with `0x00` withdrawal credentials has no withdrawal address,
so its balance stays locked until a later upgrade adds a quantum-safe way to set
one.

The registered validators that are active at the upgrade stay active up to
`MAX_ACTIVE_VALIDATORS`, by effective balance, ties broken by the lower index.
No registered validator is exiting or slashed, since Heze removes the
registration of a validator that initiates an exit or a consolidation, and
slashing initiates an exit. Every other validator that stays joins the reserve:
a registered validator beyond the cap or not yet active, and a validator that
did not register but was active and not exiting, with an execution withdrawal
address. The upgrade sets its activation, exit and withdrawable epochs to
`FAR_FUTURE_EPOCH`, so it keeps its balance and is paid a share of an active
validator's reward until its withdrawal address asks for a full exit, see
[`is_reserve_validator`](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/beacon-chain.md#new-is_reserve_validator). It is not
active in the epoch before the upgrade either, so that epoch's votes are
weighed, in justification and rewards, without the reserve. A validator that did
not register and is exited at the upgrade, such as one with `0x00` credentials,
stays active in that epoch. A registered validator that was pending activation
joins the reserve and is paid for that epoch. A registered validator's
activation eligibility epoch becomes the upgrade epoch, which marks it to fill a
seat that exits free. A validator that did not register keeps its earlier
eligibility epoch, so it is never activated.

A builder that did not register has no key to bid with. It keeps its balance and
leaves with a builder exit request, which names it by its BLS public key.

Pending deposits are kept. A top-up for a validator that did not register and is
exited is postponed until the validator is withdrawable, as for any exiting
validator, and is then applied without consuming churn, so the validator sweep
withdraws it. Every other pending deposit is applied as a deposit made after the
upgrade is.

The proposer lookahead is computed again from the upgraded state, as at the Fulu
upgrade, with the same seeds. So every proposer of the upgrade epoch and the
next is a validator that signs, and no slot goes to a validator that did not
register and is exited at the upgrade, or to one in the reserve. The upgrade
needs at least one registered validator that is active, as every later epoch
does. The PTC window is kept, so the votes it assigns to validators that did not
register are missed. Each committee in it keeps only its first `PTC_SIZE_PQ`
members, which are the members that `compute_ptc` selects for the smaller
committee.

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/fork.md`, line 24](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/fork.md#L24)

This document describes the process of the PQ upgrade.

Before the fork, validators register their XMSS public key and VRF root, and
builders their XMSS public key, through [Heze](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/heze/beacon-chain.md) PQ
registrations. At the fork, each validator and builder that registered takes its
XMSS public key in place of its BLS public key, and each validator its VRF root.
Validators and builders keep their indices.

A validator that did not register takes
`keccak256(pubkey + LEGACY_XMSS_PUBKEY_DOMAIN)` of its BLS public key as its
XMSS public key, and `keccak256(pubkey + LEGACY_VRF_ROOT_DOMAIN)` as its VRF
root. No signature verifies against that key. The validator is exited at the
fork and becomes withdrawable `UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY`
epochs later, unless it was already due to become withdrawable sooner, and the
validator sweep then withdraws its balance. A slashed validator instead keeps
its withdrawable epoch, so `process_slashings` still applies its slashing
penalty before the sweep. A validator with `0x00` withdrawal credentials has no
withdrawal address, so its balance stays locked until a later upgrade adds a
quantum-safe way to set one.

A builder that did not register takes
`keccak256(pubkey + LEGACY_XMSS_PUBKEY_DOMAIN)` of its BLS public key as its
XMSS public key, as a validator does, so a legacy deposit for it still tops it
up. It becomes withdrawable at the fork. Builder withdrawals pay its settled
builder payments to their fee recipients, and the builder sweep then withdraws
the rest of its balance to its execution address. Its unsettled payments are
settled at the fork if they have reached the payment quorum, and dropped
otherwise.

A registration is ignored if its XMSS public key is
`keccak256(pubkey + LEGACY_XMSS_PUBKEY_DOMAIN)`, where `pubkey` is the BLS
public key of a validator, or of a builder for a builder registration. This is
the key a validator or builder takes when it does not register, and anyone can
compute it. Otherwise, someone could register it for their own validator or
builder, so that two would share the same XMSS public key.

Pending deposits name their validator by BLS public key. The fork renames a
pending deposit for an existing validator to 16 zero bytes followed by that
validator's XMSS public key, so it still tops up that validator. A top-up for a
validator that did not register is postponed until the validator is
withdrawable, as for any exiting validator, and is then applied without
consuming churn, so the validator sweep withdraws it.

A pending deposit for a new validator is kept as is. It names a BLS public key,
so it is a legacy deposit. Its validator takes the XMSS public key and VRF root
that a validator that did not register takes, and it is exited at once, so the
validator sweep refunds its balance after the withdrawability delay.

The proposer lookahead and the PTC window are kept, so the slots and votes they
assign to validators that did not register are missed. Each committee in the PTC
window keeps only its first `PTC_SIZE_PQ` members, which are the members that
`compute_ptc` selects for the smaller committee.

*TODO*: Prevent registrations from stealing new deposits. A deposit for a new
validator or builder that is applied after the fork looks for the XMSS public
key `keccak256(pubkey + LEGACY_XMSS_PUBKEY_DOMAIN)` of its BLS public key.
Anyone who sees the deposit before the fork, whether pending or still on the
execution layer, can register that key for their own validator or builder. The
deposit then tops up theirs instead of creating the depositor's. One option is
for the PQ registration system contracts to require a proof of possession of
each registered XMSS public key.

</details>

## Helpers

### New `compute_validators`

> **Source:** [fast spec, lines 86–137](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/fork.md#L86).

*[New in PQ]*

```python
def compute_validators(pre: heze.BeaconState) -> Validators:
    """
    Return the validators, with those that stay but do not sign moved to the
    reserve, and the other validators that did not register exited.
    """
    epoch = heze.get_current_epoch(pre)
    # A registered validator is not exiting or slashed and has compounding
    # withdrawal credentials, since Heze removes the registration on an exit
    registered = {registration.validator_index for registration in pre.validator_pq_registrations}
    # The registered validators that are active sign, up to the cap, largest
    # effective balance first and ties by lowest index
    ranked = sorted(
        [index for index in registered if heze.is_active_validator(pre.validators[index], epoch)],
        key=lambda index: (
            MAX_EFFECTIVE_BALANCE_ELECTRA - pre.validators[index].effective_balance,
            index,
        ),
    )
    signers = set(ranked[:MAX_ACTIVE_VALIDATORS])
    validators = Validators()
    for index, validator in enumerate(pre.validators):
        validator = validator.copy()
        if ValidatorIndex(index) in signers:
            pass
        elif ValidatorIndex(index) in registered:
            # Reserve, marked to fill seats freed after the fork
            validator.activation_eligibility_epoch = epoch
            validator.activation_epoch = FAR_FUTURE_EPOCH
        elif (
            heze.is_active_validator(validator, epoch)
            and validator.exit_epoch == FAR_FUTURE_EPOCH
            and heze.has_execution_withdrawal_credential(validator)
        ):
            # Reserve, never activated
            validator.activation_epoch = FAR_FUTURE_EPOCH
        else:
            # Exited
            validator.exit_epoch = min(validator.exit_epoch, epoch)
            if not validator.slashed:
                validator.withdrawable_epoch = min(
                    validator.withdrawable_epoch,
                    Epoch(epoch + UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY),
                )
        validators.append(validator)
    return validators
```

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/fork.md`, line 139](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/fork.md#L139)

*[New in PQ:EIP8530]*

```python
def compute_validators(pre: heze.BeaconState) -> Validators:
    """
    Return the validators with their XMSS public keys and VRF roots. An
    unregistered validator gets keys derived from its BLS public key and is
    exited.
    """
    epoch = heze.get_current_epoch(pre)
    registered = {
        registration.validator_index: registration.pq_data
        for registration in get_validator_pq_registrations(pre)
    }
    validators = Validators()
    for index, validator in enumerate(pre.validators):
        if ValidatorIndex(index) in registered:
            pq_data = registered[ValidatorIndex(index)]
            pubkey = XMSSPubkey(pq_data[:32])
            vrf_root = Root(pq_data[32:])
            exit_epoch = validator.exit_epoch
            withdrawable_epoch = validator.withdrawable_epoch
        else:
            pubkey = compute_legacy_xmss_pubkey(validator.pubkey)
            vrf_root = compute_legacy_vrf_root(validator.pubkey)
            exit_epoch = min(validator.exit_epoch, epoch)
            if validator.slashed:
                withdrawable_epoch = validator.withdrawable_epoch
            else:
                withdrawable_epoch = min(
                    validator.withdrawable_epoch,
                    Epoch(epoch + UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY),
                )
        validators.append(
            Validator(
                pubkey=pubkey,
                vrf_root=vrf_root,
                withdrawal_credentials=validator.withdrawal_credentials,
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

</details>

## Fork to PQ

### Upgrading the state

> **Source:** [fast spec, lines 144–226](https://github.com/ethlabs-org/consensus-specs/blob/01c5c89433cd1c4602b5d08104ece6adb996987a/specs/_features/pq/fork.md#L144).

If `state.slot % SLOTS_PER_EPOCH == 0` and
`compute_epoch_at_slot(state.slot) == PQ_FORK_EPOCH`, an irregular state change
is made to upgrade to PQ.

```python
def upgrade_to_pq(pre: heze.BeaconState) -> BeaconState:
    epoch = heze.get_current_epoch(pre)

    post = BeaconState(
        genesis_time=pre.genesis_time,
        genesis_validators_root=pre.genesis_validators_root,
        slot=pre.slot,
        fork=Fork(
            previous_version=pre.fork.current_version,
            # [Modified in PQ]
            current_version=PQ_FORK_VERSION,
            epoch=epoch,
        ),
        latest_block_header=pre.latest_block_header,
        block_roots=pre.block_roots,
        state_roots=pre.state_roots,
        historical_roots=pre.historical_roots,
        # [Modified in PQ]
        validators=compute_validators(pre),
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
        # [Modified in PQ]
        # Removed `current_sync_committee`
        # [Modified in PQ]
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
        pending_deposits=pre.pending_deposits,
        pending_partial_withdrawals=pre.pending_partial_withdrawals,
        pending_consolidations=pre.pending_consolidations,
        # [Modified in PQ]
        proposer_lookahead=ProposerLookahead(),
        builders=pre.builders,
        next_withdrawal_builder_index=pre.next_withdrawal_builder_index,
        execution_payload_availability=pre.execution_payload_availability,
        builder_pending_payments=pre.builder_pending_payments,
        builder_pending_withdrawals=pre.builder_pending_withdrawals,
        latest_execution_payload_bid=pre.latest_execution_payload_bid,
        payload_expected_withdrawals=pre.payload_expected_withdrawals,
        # [Modified in PQ]
        ptc_window=PayloadTimelinessCommitteeWindow(
            data=[PayloadTimelinessCommittee(data=ptc[:PTC_SIZE_PQ]) for ptc in pre.ptc_window]
        ),
        validator_pq_registrations=pre.validator_pq_registrations,
        builder_pq_registrations=pre.builder_pq_registrations,
        # [New in PQ:EIP8205]
        validator_preregistrations=ValidatorPreregistrations(),
    )

    # [New in PQ]
    # The proposers of the upgrade epoch and the next are drawn from the signers
    post.proposer_lookahead = ProposerLookahead(
        data=[
            proposer_index
            for i in range(MIN_SEED_LOOKAHEAD + 1)
            for proposer_index in get_beacon_proposer_indices(post, Epoch(epoch + i))
        ]
    )

    return post
```

<details>
<summary>Regular PQ counterpart</summary>

[Source: `specs/_features/pq/fork.md`, line 335](https://github.com/ethereum/consensus-specs/blob/780d3d1f6f2d70e54adf277ae124a53b95011bc2/specs/_features/pq/fork.md#L335)

*[New in PQ:EIP8205:EIP8530]*

If `state.slot % SLOTS_PER_EPOCH == 0` and
`compute_epoch_at_slot(state.slot) == PQ_FORK_EPOCH`, an irregular state change
is made to upgrade to PQ.

*Note*: `latest_execution_payload_bid` keeps its `execution_requests_root`,
which may commit to the pre-fork `ExecutionRequests` type, whose root differs
from the PQ type even for identical content. The upgrade cannot recompute it
because the state stores only the commitment.

*Note*: `ptc_window` keeps the first `PTC_SIZE_PQ` members of each committee,
which assumes `PTC_SIZE_PQ <= PTC_SIZE`.

```python
def upgrade_to_pq(pre: heze.BeaconState) -> BeaconState:
    """
    Upgrade the ``pre`` state to PQ.
    """
    epoch = heze.get_current_epoch(pre)
    validators = compute_validators(pre)

    post = BeaconState(
        genesis_time=pre.genesis_time,
        genesis_validators_root=pre.genesis_validators_root,
        slot=pre.slot,
        fork=Fork(
            previous_version=pre.fork.current_version,
            # [Modified in PQ:EIP8530]
            current_version=PQ_FORK_VERSION,
            epoch=epoch,
        ),
        latest_block_header=pre.latest_block_header,
        block_roots=pre.block_roots,
        state_roots=pre.state_roots,
        historical_roots=pre.historical_roots,
        # [Modified in PQ:EIP8530]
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
        # [Modified in PQ:EIP8530]
        # Removed `current_sync_committee`
        # [Modified in PQ:EIP8530]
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
        # [Modified in PQ:EIP8530]
        pending_deposits=compute_pending_deposits(pre, validators),
        pending_partial_withdrawals=pre.pending_partial_withdrawals,
        pending_consolidations=pre.pending_consolidations,
        proposer_lookahead=pre.proposer_lookahead,
        # [Modified in PQ:EIP8530]
        builders=compute_builders(pre),
        next_withdrawal_builder_index=pre.next_withdrawal_builder_index,
        execution_payload_availability=pre.execution_payload_availability,
        # [Modified in PQ:EIP8530]
        builder_pending_payments=compute_builder_pending_payments(pre),
        # [Modified in PQ:EIP8530]
        builder_pending_withdrawals=compute_builder_pending_withdrawals(pre),
        latest_execution_payload_bid=pre.latest_execution_payload_bid,
        payload_expected_withdrawals=pre.payload_expected_withdrawals,
        # [Modified in PQ:EIP8530]
        ptc_window=PayloadTimelinessCommitteeWindow(
            data=[PayloadTimelinessCommittee(data=ptc[:PTC_SIZE_PQ]) for ptc in pre.ptc_window]
        ),
        # [Modified in PQ:EIP8530]
        # Removed `validator_pq_registrations`
        # [Modified in PQ:EIP8530]
        # Removed `builder_pq_registrations`
        # [New in PQ:EIP8205]
        validator_preregistrations=ValidatorPreregistrations(),
        # [New in PQ:EIP8205]
        builder_preregistrations=BuilderPreregistrations(),
        # [New in PQ:EIP8530]
        aggregation_committee_window=AggregationCommitteeWindow(),
    )

    # [New in PQ:EIP8530]
    post.aggregation_committee_window = initialize_aggregation_committee_window(post)

    return post
```

</details>

---

**Scope of this reading view — editorial.** Unselected sections are omitted, including common machinery and some representation/integration changes. This is not an exhaustive semantic diff or an amended normative spec. The pinned originals remain authoritative.

<details>
<summary>Sections omitted from this file</summary>

- Configs
- Fork trigger

</details>
