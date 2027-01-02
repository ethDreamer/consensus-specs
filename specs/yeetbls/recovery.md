# YeetBLS -- Recovery addresses

*Note*: This draft defines the consensus calculation and the required behavior
of a separately deployed factory. The deployment and creation code are TBD.

## Overview

A single factory deploys one claim contract per validator on demand. The
[upgrade](fork.md) computes each destination locally. An
[EIP-4895](https://eips.ethereum.org/EIPS/eip-4895) withdrawal credits the
destination without a callback. The account may already hold ETH when the
factory deploys the contract there. A positive balance alone does not prevent
deployment under [EIP-684](https://eips.ethereum.org/EIPS/eip-684).

## Deployment parameters

| Name                           | Value                |
| ------------------------------ | -------------------- |
| `RECOVERY_FACTORY_ADDRESS`     | `ExecutionAddress()` |
| `RECOVERY_CLAIM_CREATION_CODE` | `b""`                |

These empty placeholders disable the transition. Before scheduling a fork,
publish the network's factory address, its runtime code hash and the **exact
bytes** of the claim creation code, excluding constructor arguments. Pin them in
the network specification and verify the immutable deployment on the canonical
execution chain. Pin the verifier address, code and network parameters as well.
The factory, claim and verifier must have no upgrade, administrator withdrawal
or arbitrary initialization path. Changing compiler settings or metadata can
change every address.

### New `assert_recovery_config`

```python
def assert_recovery_config() -> None:
    assert RECOVERY_FACTORY_ADDRESS != ExecutionAddress()
    assert len(RECOVERY_CLAIM_CREATION_CODE) > 0
```

### New `compute_legacy_claim_address`

Use [CREATE2](https://eips.ethereum.org/EIPS/eip-1014) with a zero salt. The
constructor takes `(uint64 validatorIndex, bytes32 withdrawalCredentials)`.
Solidity ABI encoding left-pads the unsigned index to 32 bytes in big-endian
order. Append the full 32-byte credential, including its zero prefix. There is
no selector, SSZ serialization or length prefix. Use Ethereum Keccak-256 for
both hashes. The claim's runtime bytecode hash cannot replace the init code
hash.

```python
def compute_legacy_claim_address(
    validator_index: ValidatorIndex, withdrawal_credentials: Bytes32
) -> ExecutionAddress:
    assert_recovery_config()
    assert withdrawal_credentials[:1] == BLS_WITHDRAWAL_PREFIX
    args = int(validator_index).to_bytes(32, "big") + bytes(withdrawal_credentials)
    init_code_hash = keccak256(RECOVERY_CLAIM_CREATION_CODE + args)
    preimage = b"\xff" + bytes(RECOVERY_FACTORY_ADDRESS) + bytes(32) + bytes(init_code_hash)
    return ExecutionAddress(keccak256(preimage)[12:])
```

## Claiming funds

Anyone can deploy the claim contract or relay a proof. The factory fixes a
single [verifier](contracts/WithdrawalVerifier.sol) at deployment. The claim
reads that verifier from the factory during construction. Neither the deployer
of an individual claim nor a relayer chooses the verifier.

```solidity
address account = factory.deployClaimContract(validatorIndex, withdrawalCredentials);
RecoveryClaim(account).claim(destination, proof);
```

The [claim contract](contracts/RecoveryClaim.sol) supplies the stored index and
credential to the verifier along with the requested destination and opaque
proof. The verifier MUST authenticate all three values on the intended network.
It MUST reject invalid proofs. The proof format is deliberately open.

For example, a BLS verifier could check the withdrawal key against the
credential and verify the original signed
[Izar address change](../izar/beacon-chain.md#new-is_valid_bls_to_execution_change).
Another verifier could prove authority without revealing the public key. These
choices have different trust assumptions. A BLS verifier retains the risk of a
forged authorization. The draft includes only a test verifier.

The first accepted proof permanently binds a nonzero destination distinct from
the claim contract. The contract forwards its entire balance. A failed transfer
reverts the binding. Anyone can call `sweep()` to forward later credits to the
same destination, even if the proof preceded the withdrawal.

## Deployment checks

Before activation, compare every outstanding derived address with the factory's
answer. Check for collisions, reserved addresses, nonzero nonces and unexpected
code. An already deployed instance must match the intended immutable claim. Test
deployment both before and after funding, repeat delivery, rejected proofs, and
transfers to contracts. Verify the worst-case fork cost using the final creation
code and snapshot size. These checks are deployment work, outside the consensus
state transition.

## Address vector

For address derivation tests only, use factory
`0x1111111111111111111111111111111111111111`, creation code `0x60006000fd`
(deliberately reverts), index `12345`, and credentials
`0x00ababababababababababababababababababababababababababababababab`.

- Init code hash:
  `0x7dac6a52e01ed3734b8e64af293b8636eadd9f88aa19a5825053c8568b44665b`
- Claim address: `0xb5523f02bdf2afbfe0455973c70947ddcb7a2d99`
