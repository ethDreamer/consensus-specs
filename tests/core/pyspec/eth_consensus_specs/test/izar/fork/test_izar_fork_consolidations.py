from eth_consensus_specs.test.context import (
    default_activation_threshold,
    default_balances_electra,
    spec_test,
    with_custom_state,
    with_phases,
)
from eth_consensus_specs.test.helpers.constants import HEZE, IZAR
from eth_consensus_specs.test.heze.block_processing.test_process_validator_pq_registration_request import (
    prepare_validator_pq_consolidation_request,
)
from eth_consensus_specs.test.utils import with_meta_tags


def register_validators(spec, state, sweep_threshold=8192):
    for index, validator in enumerate(state.validators):
        state.validator_pq_registrations.append(
            spec.ValidatorPQRegistration(
                validator_index=index,
                target_index=index,
                pq_data=validator.pubkey + spec.Bytes32(),
                sweep_threshold=sweep_threshold,
            )
        )


def register_pq_consolidation(spec, state, source, target):
    request = prepare_validator_pq_consolidation_request(spec, state, source, target)
    spec.process_validator_pq_registration_request(state, request)


def run_fork_test(post_spec, pre):
    yield "pre", pre
    post = post_spec.upgrade_to_izar(pre.copy())
    yield "post", post

    assert len(post.pending_consolidations) == 0
    assert sum(post.balances) == sum(pre.balances)
    assert post.earliest_consolidation_epoch == pre.earliest_consolidation_epoch
    assert post.consolidation_balance_to_consume == pre.consolidation_balance_to_consume
    return post


@with_phases(phases=[HEZE], other_phases=[IZAR])
@spec_test
@with_custom_state(default_balances_electra, default_activation_threshold)
@with_meta_tags({"fork": IZAR})
def test_fork_pending_then_pq_consolidation(spec, phases, state):
    source, intermediate, target = 0, 1, 2
    register_validators(spec, state)
    spec.initiate_validator_consolidation(state, source, intermediate)
    register_pq_consolidation(spec, state, intermediate, target)
    excess = spec.EFFECTIVE_BALANCE_INCREMENT
    state.balances[source] += excess

    post = yield from run_fork_test(phases[IZAR], state)

    assert post.balances[source] == excess
    assert post.validators[source].exit_epoch == post.fork.epoch
    assert post.validators[source].withdrawable_epoch == state.validators[source].withdrawable_epoch
    assert post.balances[intermediate] == post.validators[intermediate].effective_balance == 0
    assert post.balances[target] == 3 * spec.MAX_EFFECTIVE_BALANCE_ELECTRA
    assert post.validators[target].effective_balance == post.balances[target]


@with_phases(phases=[HEZE], other_phases=[IZAR])
@spec_test
@with_custom_state(default_balances_electra, default_activation_threshold)
@with_meta_tags({"fork": IZAR})
def test_fork_chained_pending_consolidations(spec, phases, state):
    source, intermediate, target = 0, 1, 2
    register_validators(spec, state)
    state.validators[intermediate].effective_balance = spec.MIN_ACTIVATION_BALANCE
    state.balances[intermediate] = spec.MIN_ACTIVATION_BALANCE
    spec.initiate_validator_consolidation(state, source, intermediate)
    spec.initiate_validator_consolidation(state, intermediate, target)

    post = yield from run_fork_test(phases[IZAR], state)

    # Unlike a PQ consolidation, the second pending transfer uses the old effective balance.
    assert post.balances[source] == 0
    assert post.balances[intermediate] == state.balances[source]
    assert post.balances[target] == state.balances[target] + spec.MIN_ACTIVATION_BALANCE


@with_phases(phases=[HEZE], other_phases=[IZAR])
@spec_test
@with_custom_state(default_balances_electra, default_activation_threshold)
@with_meta_tags({"fork": IZAR})
def test_fork_pending_consolidation_reduces_pq_capacity(spec, phases, state):
    pending_source, pq_source, target = 0, 1, 2
    register_validators(spec, state, sweep_threshold=5120)
    spec.initiate_validator_consolidation(state, pending_source, target)
    register_pq_consolidation(spec, state, pq_source, target)

    post = yield from run_fork_test(phases[IZAR], state)

    # The pending transfer fills 2048 ETH of headroom, leaving 1024 ETH for PQ.
    unit = spec.EFFECTIVE_BALANCE_INCREMENT
    assert post.balances[pending_source] == 0
    assert post.balances[pq_source] == post.validators[pq_source].effective_balance == 1024 * unit
    assert post.balances[target] == post.validators[target].effective_balance == 5120 * unit


@with_phases(phases=[HEZE], other_phases=[IZAR])
@spec_test
@with_custom_state(default_balances_electra, default_activation_threshold)
@with_meta_tags({"fork": IZAR})
def test_fork_pending_consolidation_preserves_sweep_threshold(spec, phases, state):
    source, target = 0, 1
    register_validators(spec, state, sweep_threshold=3072)
    spec.initiate_validator_consolidation(state, source, target)

    post = yield from run_fork_test(phases[IZAR], state)

    validator = post.validators[target]
    assert post.balances[source] == 0
    assert post.balances[target] == 2 * spec.MAX_EFFECTIVE_BALANCE_ELECTRA
    assert validator.max_effective_balance == 3072 * spec.EFFECTIVE_BALANCE_INCREMENT
    assert validator.effective_balance == validator.max_effective_balance
    assert phases[IZAR].is_partially_withdrawable_validator(validator, post.balances[target])


@with_phases(phases=[HEZE], other_phases=[IZAR])
@spec_test
@with_custom_state(default_balances_electra, default_activation_threshold)
@with_meta_tags({"fork": IZAR})
def test_fork_pending_consolidation_into_unregistered_target(spec, phases, state):
    source, pq_source, target = 0, 1, 2
    register_validators(spec, state)
    spec.initiate_validator_consolidation(state, source, target)
    register_pq_consolidation(spec, state, pq_source, target)
    spec.remove_validator_pq_registration(state, target)
    state.balances[source] -= spec.EFFECTIVE_BALANCE_INCREMENT

    post = yield from run_fork_test(phases[IZAR], state)

    assert post.balances[source] == 0
    assert post.balances[pq_source] == state.balances[pq_source]
    assert post.balances[target] == state.balances[source] + state.balances[target]
    assert post.validators[target].exit_epoch == post.fork.epoch


@with_phases(phases=[HEZE], other_phases=[IZAR])
@spec_test
@with_custom_state(default_balances_electra, default_activation_threshold)
@with_meta_tags({"fork": IZAR})
def test_fork_skips_slashed_pending_source(spec, phases, state):
    slashed, source, target = 0, 1, 2
    register_validators(spec, state)
    spec.initiate_validator_consolidation(state, slashed, target)
    spec.initiate_validator_consolidation(state, source, target)
    state.validators[slashed].slashed = True

    post = yield from run_fork_test(phases[IZAR], state)

    assert post.balances[slashed] == state.balances[slashed]
    assert (
        post.validators[slashed].withdrawable_epoch == state.validators[slashed].withdrawable_epoch
    )
    assert post.balances[source] == 0
    assert post.balances[target] == state.balances[source] + state.balances[target]


@with_phases(phases=[HEZE], other_phases=[IZAR])
@spec_test
@with_custom_state(default_balances_electra, default_activation_threshold)
@with_meta_tags({"fork": IZAR})
def test_fork_consolidations_preserve_builder_payment_quorum(spec, phases, state):
    source, intermediate, target = 0, 1, 2
    register_validators(spec, state)
    spec.initiate_validator_consolidation(state, source, intermediate)
    register_pq_consolidation(spec, state, intermediate, target)

    # Neither debiting the PQ source nor crediting its target changes the Heze quorum.
    quorum = spec.get_builder_payment_quorum_threshold(state)
    for index, weight in enumerate((quorum, quorum - 1)):
        state.builder_pending_payments[index] = spec.BuilderPendingPayment(
            weight=weight,
            withdrawal=spec.BuilderPendingWithdrawal(builder_index=index, amount=1),
        )

    post = yield from run_fork_test(phases[IZAR], state)

    assert list(post.builder_pending_withdrawals) == [state.builder_pending_payments[0].withdrawal]
