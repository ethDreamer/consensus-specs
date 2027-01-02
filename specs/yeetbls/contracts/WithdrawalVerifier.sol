// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

/// @notice The chosen proof scheme defines the contents of proof.
/// @dev Authorize the destination for every withdrawal under this credential.
/// Bind the proof to this network and recovery deployment.
/// A scheme may prove control without disclosing the withdrawal public key.
interface IWithdrawalVerifier {
    function verifyWithdrawal(bytes32 withdrawalCredentials, address destination, bytes calldata proof)
        external
        view
        returns (bool);
}

/// @notice The claim reads this once, from its deploying factory.
interface IRecoveryConfiguration {
    function verifier() external view returns (IWithdrawalVerifier);
}
