"""Check the handoff independently of the proof scheme chosen on the EL."""

import pytest

from eth_consensus_specs.test import context
from eth_consensus_specs.test.helpers.constants import IZAR, YEETBLS
from eth_consensus_specs.test.helpers.specs import spec_targets

CREDENTIAL = b"\x00" + b"\xab" * 31


@pytest.fixture
def fork(monkeypatch):
    specs = spec_targets[context.DEFAULT_TEST_PRESET]
    post = specs[YEETBLS]
    # Test vectors only. The creation code deliberately reverts.
    monkeypatch.setattr(post, "RECOVERY_FACTORY_ADDRESS", post.ExecutionAddress(b"\x11" * 20))
    monkeypatch.setattr(post, "RECOVERY_CLAIM_CREATION_CODE", bytes.fromhex("60006000fd"))
    return specs[IZAR], post


def test_address_vector(fork):
    _, post = fork
    address = post.compute_legacy_claim_address(12345, CREDENTIAL)
    assert address == bytes.fromhex("b5523f02bdf2afbfe0455973c70947ddcb7a2d99")
    assert address != post.compute_legacy_claim_address(12346, CREDENTIAL)
    with pytest.raises(AssertionError):
        post.compute_legacy_claim_address(12345, b"\x01" + CREDENTIAL[1:])


def test_missing_deployment(fork, monkeypatch):
    izar, post = fork
    monkeypatch.setattr(post, "RECOVERY_CLAIM_CREATION_CODE", b"")
    with pytest.raises(AssertionError):
        post.upgrade_to_yeetbls(izar.BeaconState())


def test_fork_boundary(fork, monkeypatch):
    izar, post = fork
    monkeypatch.setattr(
        post, "config", post.config._replace(IZAR_FORK_EPOCH=2, YEETBLS_FORK_EPOCH=4)
    )
    assert post.compute_fork_version(3) == izar.config.IZAR_FORK_VERSION
    assert post.compute_fork_version(4) == post.config.YEETBLS_FORK_VERSION
    assert hasattr(izar.BeaconBlockBody(), "bls_to_execution_changes")
    assert not hasattr(post.BeaconBlockBody(), "bls_to_execution_changes")
    assert not hasattr(post, "validate_bls_to_execution_change_gossip")
    assert not hasattr(post, "process_bls_to_execution_change")
    assert not hasattr(post.upgrade_to_yeetbls(izar.BeaconState()), "legacy_withdrawal_credentials")


def test_only_unclaimed_snapshot_entries_migrate(fork):
    izar, post = fork
    pre = izar.BeaconState(slot=izar.SLOTS_PER_EPOCH)
    pre.fork.current_version = izar.config.IZAR_FORK_VERSION
    pre.next_withdrawal_index = 9
    pre.payload_expected_withdrawals.append(izar.Withdrawal(index=8, amount=10))
    # Index 0 is absent from the snapshot. Index 1 already chose a destination.
    for index in range(5):
        pre.validators.append(
            izar.Validator(
                version=izar.BLS_VALIDATOR_VERSION,
                max_effective_balance=izar.MIN_ACTIVATION_BALANCE,
                effective_balance=izar.MIN_ACTIVATION_BALANCE,
            )
        )
        pre.balances.append(izar.MIN_ACTIVATION_BALANCE)
        if index:
            pre.legacy_withdrawal_credentials.append(
                izar.LegacyWithdrawalCredential(
                    validator_index=index, withdrawal_credentials=CREDENTIAL
                )
            )
    pre.validators[1].version = izar.ETH1_VALIDATOR_VERSION
    pre.validators[1].execution_address = izar.ExecutionAddress(b"\x23" * 20)
    pre.validators[3].slashed = True
    pre.validators[3].withdrawable_epoch = 5
    pre.balances[4] = 0
    original_root = pre.hash_tree_root()

    state = post.upgrade_to_yeetbls(pre)
    assert state.fork.previous_version == pre.fork.current_version
    assert state.fork.current_version == post.config.YEETBLS_FORK_VERSION
    assert state.fork.epoch == 1
    assert state.balances == pre.balances
    assert state.payload_expected_withdrawals == pre.payload_expected_withdrawals
    assert state.next_withdrawal_index == 9
    assert state.validators[0] == pre.validators[0]
    assert state.validators[1] == pre.validators[1]
    for index in (2, 3, 4):
        expected = pre.validators[index].copy()
        expected.version = post.ETH1_VALIDATOR_VERSION
        expected.execution_address = post.compute_legacy_claim_address(index, CREDENTIAL)
        assert state.validators[index] == expected

    # Only the ordinary sweep pays. A slashed validator still waits.
    payments, _, _ = post.get_validators_sweep_withdrawals(state, 9, [])
    assert [w.validator_index for w in payments] == [1, 2]
    assert payments[1].address == state.validators[2].execution_address
    assert payments[1].amount == pre.balances[2]
    state.slot = post.SLOTS_PER_EPOCH * 5
    payments, _, _ = post.get_validators_sweep_withdrawals(state, 9, [])
    assert [w.validator_index for w in payments] == [1, 2, 3]
    assert pre.hash_tree_root() == original_root
