# YeetBLS

**Draft after
[Izar #6150](https://github.com/ethereum/consensus-specs/pull/6150).** Move the
remaining BLS withdrawal claims to the execution layer. Keep the ordinary
withdrawal sweep and retire the consensus-layer address change.

## One withdrawal credential, one claim

Suppose validators 12345 and 67890 still share a `0x00` withdrawal credential at
the fork.

1. **At the fork**, derive one CREATE2 address from the credential and set it on
   both validators. Each keeps its own balance, exit epoch and withdrawal
   schedule.
2. **When each validator is eligible**, the ordinary sweep sends its ETH to the
   shared address. The address can hold ETH before any code exists there.
3. **Whenever the owner is ready**, anyone can deploy the claim contract and
   relay one proof authorizing a permanent destination for both validators. The
   contract pays out its entire balance. If the second withdrawal arrives later,
   anyone can call `sweep()` to forward it to the same destination.

```solidity
address predicted = factory.getClaimAddress(credentials);
address account = factory.deployClaimContract(credentials);
assert(account == predicted);
RecoveryClaim(account).claim(destination, proof);
```

An address change already included in Izar wins. The upgrade skips that
validator. After the upgrade, the CL drops the credential list, block operation
and gossip topic. Recovery needs no historical Merkle proof or new EL opcode.

## What to read

- [Fork transition](fork.md) and [CREATE2 calculation](recovery.md)
- [Beacon chain](beacon-chain.md), [networking](p2p-interface.md) and
  [validator guide](validator.md)
- [Factory](contracts/RecoveryFactory.sol), [claim](contracts/RecoveryClaim.sol)
  and [verifier interface](contracts/WithdrawalVerifier.sol)

## What remains open

The verifier decides what proves withdrawal authority. Its address is fixed when
the factory is deployed. A BLS signature is one option. The interface also
permits a different proof scheme. **The test verifier checks wiring only. It
provides no security.** No production verifier or deployment is specified.

Activation is disabled. Before scheduling, select and review a verifier, deploy
the immutable factory, pin the address and exact claim creation code, and run
the [deployment checks](recovery.md#deployment-checks).

## Focused tests

From the repository root with the Python test dependencies and Foundry
installed:

```sh
python -m pysetup.generate_specs --all-forks
python -m pytest tests/core/pyspec/eth_consensus_specs/test/yeetbls \
    --fork=yeetbls --preset=minimal --preset=mainnet
cd specs/yeetbls/contracts
forge test
```
