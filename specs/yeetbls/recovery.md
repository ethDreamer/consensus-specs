# YeetBLS -- Recovery addresses

*Note*: This draft defines the consensus calculation and the required behavior
of a separately deployed factory. The deployment and creation code are TBD.

## Overview

A single factory deploys one claim contract per withdrawal credential on demand.
The [upgrade](fork.md) computes each destination locally. An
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
constructor takes a single `bytes32 withdrawalCredentials` argument. Append
`abi.encode(withdrawalCredentials)` to the creation code. The encoded argument
is exactly 32 bytes, including the zero prefix. The validator index plays no
part in the address. Use Ethereum Keccak-256 for both hashes.

```python
def compute_legacy_claim_address(withdrawal_credentials: Bytes32) -> ExecutionAddress:
    assert_recovery_config()
    assert withdrawal_credentials[:1] == BLS_WITHDRAWAL_PREFIX
    init_code_hash = keccak256(RECOVERY_CLAIM_CREATION_CODE + bytes(withdrawal_credentials))
    preimage = b"\xff" + bytes(RECOVERY_FACTORY_ADDRESS) + bytes(32) + bytes(init_code_hash)
    return ExecutionAddress(keccak256(preimage)[12:])
```

## Claiming funds

Anyone can deploy the claim contract or relay a proof. The factory fixes a
single [verifier](contracts/WithdrawalVerifier.sol) at deployment. The claim
reads that verifier from the factory during construction. Neither the deployer
of an individual claim nor a relayer chooses the verifier.

```solidity
address account = factory.deployClaimContract(withdrawalCredentials);
RecoveryClaim(account).claim(destination, proof);
```

The [claim contract](contracts/RecoveryClaim.sol) supplies the stored
credential, requested destination and opaque proof to the verifier. The verifier
MUST verify that the owner authorized that destination for **all withdrawals
under this credential**. The proof MUST bind the authorization to the intended
network and recovery deployment. An
[Izar address change](../izar/beacon-chain.md#new-is_valid_bls_to_execution_change)
authorizes a single validator and MUST NOT suffice for this purpose. The proof
format remains open. The draft includes only a test verifier.

The first accepted proof permanently binds a nonzero destination distinct from
the claim contract. The contract forwards its entire balance. If this initial
transfer fails, the claim reverts and the destination remains unset. Anyone can
call `sweep()` to forward later credits to the same destination, even if the
proof preceded the withdrawal. The destination must continue to accept ETH via a
call with empty calldata. If it later refuses payment, subsequent credits remain
in the claim contract until it accepts them.

## Deployment checks

Before activation, compare the address for each distinct outstanding credential
with the factory's answer. Check for collisions between distinct credentials,
reserved addresses and unexpected code or nonces. An already deployed instance
must match the intended immutable claim for that credential. Test deployment
both before and after funding, repeat delivery, rejected proofs, and transfers
to contracts. Verify the worst-case fork cost using the final creation code and
snapshot size. These checks are deployment work, outside the consensus state
transition.

## Address vector

For address derivation tests only, use factory
`0x1111111111111111111111111111111111111111`, creation code `0x60006000fd`
(deliberately reverts), and credentials
`0x00ababababababababababababababababababababababababababababababab`.

- Init code hash:
  `0x2c7a62ecaa330c38d1a63cb850f8ef5eeeeda9b233f8e7bbf96e7d48a6d8a312`
- Claim address: `0xfb7715d8d52cd652d66238339af3081925ce1b46`
