// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {IRecoveryConfiguration, IWithdrawalVerifier} from "./WithdrawalVerifier.sol";
import {RecoveryClaim} from "./RecoveryClaim.sol";

/// @notice Permissionless CREATE2 deployment for YeetBLS withdrawal addresses.
/// @dev The factory address and exact RecoveryClaim creation code are consensus inputs.
contract RecoveryFactory is IRecoveryConfiguration {
    IWithdrawalVerifier public immutable override verifier;

    error InvalidVerifier();

    constructor(IWithdrawalVerifier verifier_) {
        if (address(verifier_).code.length == 0) revert InvalidVerifier();
        verifier = verifier_;
    }

    event ClaimDeployed(uint64 indexed validatorIndex, bytes32 indexed withdrawalCredentials, address claim);

    function getClaimAddress(uint64 validatorIndex, bytes32 withdrawalCredentials) public view returns (address) {
        if (withdrawalCredentials[0] != 0x00) revert RecoveryClaim.InvalidCredentialPrefix();

        bytes32 initCodeHash = keccak256(
            bytes.concat(type(RecoveryClaim).creationCode, abi.encode(validatorIndex, withdrawalCredentials))
        );
        bytes32 digest = keccak256(abi.encodePacked(hex"ff", address(this), bytes32(0), initCodeHash));
        return address(uint160(uint256(digest)));
    }

    function deployClaimContract(uint64 validatorIndex, bytes32 withdrawalCredentials)
        external
        returns (address claim)
    {
        claim = getClaimAddress(validatorIndex, withdrawalCredentials);
        if (claim.code.length != 0) return claim;

        // A prefunded address can still receive code through CREATE2.
        RecoveryClaim deployed = new RecoveryClaim{salt: bytes32(0)}(validatorIndex, withdrawalCredentials);
        assert(address(deployed) == claim);
        emit ClaimDeployed(validatorIndex, withdrawalCredentials, claim);
    }
}
