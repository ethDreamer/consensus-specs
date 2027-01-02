// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

/// @notice The chosen proof scheme defines the contents of proof.
/// @dev Authenticate the exact index, credential and destination on this network.
/// A scheme may prove control without disclosing the withdrawal public key.
interface IWithdrawalVerifier {
    function verifyWithdrawal(
        uint64 validatorIndex,
        bytes32 withdrawalCredentials,
        address destination,
        bytes calldata proof
    ) external view returns (bool);
}

/// @notice The claim reads this once, from its deploying factory.
interface IRecoveryConfiguration {
    function verifier() external view returns (IWithdrawalVerifier);
}
