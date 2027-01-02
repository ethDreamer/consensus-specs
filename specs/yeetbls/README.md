# YeetBLS

**Draft after
[Izar #6150](https://github.com/ethereum/consensus-specs/pull/6150).** Move the
remaining BLS withdrawal claims to the execution layer. Keep the ordinary
withdrawal sweep and retire the consensus-layer address change.

## One validator, one address

Suppose validator 12345 still has a `0x00` withdrawal credential at the fork.

1. **At the fork**, derive a CREATE2 address from the validator index and
   credential. Set that address on the validator. Its balance, exit epoch and
   withdrawal schedule stay the same.
2. **When eligible**, the ordinary sweep sends ETH to that address. The address
   can hold ETH before any code exists there.
3. **Whenever the owner is ready**, anyone can deploy the claim contract at that
   address and relay the owner's proof. The proof binds the destination. Later
   credits can be forwarded there by anyone.

```solidity
address predicted = factory.getClaimAddress(12345, credentials);
address account = factory.deployClaimContract(12345, credentials);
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
