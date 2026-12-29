from eth_consensus_specs.test.context import (
    fork_epochs_at_genesis,
    spec_configured_state_test,
    with_izar_and_later,
    with_presets,
)
from eth_consensus_specs.test.helpers.constants import IZAR, MINIMAL
from eth_consensus_specs.test.helpers.fork_choice import get_genesis_forkchoice_store_and_block
from eth_consensus_specs.test.helpers.izar.attesting_set import (
    CHURN,
    get_core,
    NO_ORBIT,
    outside_core,
)
from eth_consensus_specs.test.helpers.state import next_epoch
from eth_consensus_specs.test.helpers.withdrawals import set_compounding_withdrawal_credential

ETH = 10**9
CAP = 48


@with_izar_and_later
@spec_configured_state_test(
    {
        **fork_epochs_at_genesis(IZAR),
        **NO_ORBIT,
        **CHURN,
        "CORE_SIZE": CAP,
    }
)
def test_top_up_at_epoch_end_ranks_candidate_into_core(spec, state):
    """
    The attesting set update ranks candidates by the effective balances the
    same epoch transition has just updated: a candidate below every validator
    of a full core, whose balance was topped up during the epoch, enters the
    core of the epoch after next.
    """
    next_epoch(spec, state)
    outside = list(range(CAP, len(state.validators)))
    outside_core(spec, state, outside)
    candidate = outside[0]
    set_compounding_withdrawal_credential(spec, state, candidate)
    # Below the core's 32 ETH until the effective balance update
    state.validators[candidate].effective_balance = 31 * ETH
    state.balances[candidate] = 40 * ETH
    epoch = spec.get_current_epoch(state) + spec.MIN_SEED_LOOKAHEAD + 1
    assert len(get_core(spec, state, epoch - 1)) == CAP
    assert all(state.validators[index].effective_balance == 32 * ETH for index in range(CAP))
    slots = spec.SLOTS_PER_EPOCH - state.slot % spec.SLOTS_PER_EPOCH

    yield "pre", state
    yield "slots", int(slots)
    spec.process_slots(state, state.slot + slots)
    yield "post", state

    assert state.validators[candidate].effective_balance > 32 * ETH
    assert candidate in get_core(spec, state, epoch)
    assert len(get_core(spec, state, epoch)) == CAP


@with_izar_and_later
@with_presets([MINIMAL])
@spec_configured_state_test(
    {
        **fork_epochs_at_genesis(IZAR),
        "CORE_SIZE": 8,
        "CORE_SIZE_MAX": 40,
        "CORE_SIZE_CYCLE_EPOCHS": 4,
        "ORBIT_SIZE": 8,
    }
)
def test_core_size_cycle(spec, state):
    """
    Grow and wrap the core with a fixed orbit. Only even-indexed validators
    vote, and only those in the selected core contribute to the score.
    """
    targets = [8, 16, 24, 40, 8, 16]
    store, block = get_genesis_forkchoice_store_and_block(spec, state)
    root = block.hash_tree_root()
    node = spec.ForkChoiceNode(root, spec.PAYLOAD_STATUS_PENDING)
    for index in range(0, len(state.validators), 2):
        store.latest_messages[index] = spec.LatestMessage(
            slot=state.slot, root=root, payload_present=False
        )

    yield "pre", state
    yield "slots", (len(targets) - 1) * int(spec.SLOTS_PER_EPOCH)
    for epoch, target in enumerate(targets):
        if epoch > 0:
            next_epoch(spec, state)
        attesting_set = spec.get_attesting_set(state, spec.Epoch(epoch))
        assert len(attesting_set.core) == target
        assert len(attesting_set.orbit) == 8
        assert set(attesting_set.core).isdisjoint(attesting_set.orbit)
        balance = sum(state.validators[i].effective_balance for i in attesting_set.core)
        voting_balance = sum(
            state.validators[i].effective_balance for i in attesting_set.core if i % 2 == 0
        )
        assert spec.get_attestation_score(store, node, state) == voting_balance
        assert spec.calculate_committee_fraction(state, 100) == int(balance) // int(
            spec.SLOTS_PER_EPOCH
        )
    yield "post", state
