// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {IRecoveryConfiguration, IWithdrawalVerifier} from "./WithdrawalVerifier.sol";

/// @notice One legacy validator's payout account. The withdrawal sweep can credit
/// this address before or after deployment, without executing any contract code.
contract RecoveryClaim {
    IWithdrawalVerifier public immutable verifier;
    uint64 public immutable validatorIndex;
    bytes32 public immutable withdrawalCredentials;
    address payable public boundDestination;
    bool private paying;

    error InvalidCredentialPrefix();
    error InvalidDestination();
    error DestinationAlreadyBound();
    error DestinationNotBound();
    error InvalidAuthorization();
    error ReentrantPayout();
    error TransferFailed();

    event DestinationBound(address indexed destination);
    event Paid(address indexed destination, uint256 amount);

    constructor(uint64 index, bytes32 credentials) {
        if (credentials[0] != 0x00) revert InvalidCredentialPrefix();
        verifier = IRecoveryConfiguration(msg.sender).verifier();
        validatorIndex = index;
        withdrawalCredentials = credentials;
    }

    /// @notice Anyone may relay a proof, including before the first withdrawal.
    function claim(address payable destination, bytes calldata proof) external {
        if (boundDestination != address(0)) revert DestinationAlreadyBound();
        if (destination == address(0) || destination == address(this)) revert InvalidDestination();
        if (!verifier.verifyWithdrawal(validatorIndex, withdrawalCredentials, destination, proof)) {
            revert InvalidAuthorization();
        }

        boundDestination = destination;
        emit DestinationBound(destination);
        _pay(destination);
    }

    /// @notice Forward later credits to the same address without another signature.
    function sweep() external {
        address payable destination = boundDestination;
        if (destination == address(0)) revert DestinationNotBound();
        _pay(destination);
    }

    function _pay(address payable destination) private {
        if (paying) revert ReentrantPayout();
        uint256 amount = address(this).balance;
        if (amount == 0) return;

        paying = true;
        (bool ok,) = destination.call{value: amount}("");
        if (!ok) revert TransferFailed();
        paying = false;
        emit Paid(destination, amount);
    }
}
