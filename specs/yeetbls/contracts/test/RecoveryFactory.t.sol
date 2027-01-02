// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.24;

import {IWithdrawalVerifier} from "../WithdrawalVerifier.sol";
import {RecoveryFactory} from "../RecoveryFactory.sol";
import {RecoveryClaim} from "../RecoveryClaim.sol";

interface RecoveryVm {
    function deal(address account, uint256 amount) external;
    function prank(address sender) external;
    function expectRevert(bytes4 selector) external;
}

/// @dev Test-only verifier. The proof here checks argument plumbing, not ownership.
contract FixtureVerifier is IWithdrawalVerifier {
    function verifyWithdrawal(bytes32 credentials, address destination, bytes calldata proof)
        external
        view
        override
        returns (bool)
    {
        return keccak256(proof) == keccak256(abi.encode(block.chainid, msg.sender, credentials, destination));
    }
}

contract RecoveryFactoryTest {
    RecoveryVm private constant vm = RecoveryVm(address(uint160(uint256(keccak256("hevm cheat code")))));
    bytes32 private constant CREDENTIALS = 0x00ababababababababababababababababababababababababababababababab;
    address payable private constant OWNER = payable(address(0xcafe));

    RecoveryFactory private factory;
    IWithdrawalVerifier private verifier;
    RecoveryClaim private account;
    bool private refuse;
    bool private sawBoundDestination;

    function setUp() public {
        verifier = new FixtureVerifier();
        factory = new RecoveryFactory(verifier);
        account = RecoveryClaim(factory.getClaimAddress(CREDENTIALS));
    }

    function auth(address destination) private view returns (bytes memory) {
        return abi.encode(block.chainid, address(account), CREDENTIALS, destination);
    }

    function deploy() private {
        require(factory.deployClaimContract(CREDENTIALS) == address(account));
    }

    function testInvalidVerifierRejected() public {
        vm.expectRevert(RecoveryFactory.InvalidVerifier.selector);
        new RecoveryFactory(IWithdrawalVerifier(address(0)));
    }

    function testPrefundedAddressAndRepeatDeployment() public {
        require(address(account).code.length == 0);
        vm.deal(address(account), 32 ether);

        vm.prank(address(0xaaaa));
        deploy();
        require(address(account).code.length > 0);
        require(account.withdrawalCredentials() == CREDENTIALS);
        require(account.verifier() == verifier && factory.verifier() == verifier);
        require(account.boundDestination() == address(0));

        vm.prank(address(0xbbbb));
        deploy();
        require(address(account).balance == 32 ether);
        account.claim(OWNER, auth(OWNER));
        require(OWNER.balance == 32 ether);
    }

    function testSharedCredentialReceivesMultipleWithdrawalsWithOneProof() public {
        // Two validators have already been swept when the owner claims.
        vm.deal(address(account), 32 ether);
        vm.deal(address(account), address(account).balance + 36 ether);
        deploy();
        account.claim(OWNER, auth(OWNER));
        require(OWNER.balance == 68 ether);

        // A third validator becomes withdrawable later. No second proof is required.
        address sameAccount = factory.deployClaimContract(CREDENTIALS);
        require(sameAccount == address(account));
        vm.deal(sameAccount, 35 ether);
        vm.prank(address(0x1234));
        RecoveryClaim(sameAccount).sweep();
        require(OWNER.balance == 103 ether && sameAccount.balance == 0);
    }

    function testDistinctCredentialsHaveIndependentDestinations() public {
        deploy();
        bytes32 otherCredentials = CREDENTIALS ^ bytes32(uint256(1));
        RecoveryClaim other = RecoveryClaim(factory.deployClaimContract(otherCredentials));
        require(address(other) != address(account));

        account.claim(OWNER, auth(OWNER));
        require(other.boundDestination() == address(0));
        address payable secondOwner = payable(address(0xdead));
        other.claim(secondOwner, abi.encode(block.chainid, address(other), otherCredentials, secondOwner));
        require(account.boundDestination() == OWNER && other.boundDestination() == secondOwner);
    }

    function testNonBlsCredentialRejected() public {
        bytes32 bad = bytes32(uint256(1) << 248) | CREDENTIALS;
        vm.expectRevert(RecoveryClaim.InvalidCredentialPrefix.selector);
        factory.deployClaimContract(bad);
    }

    function testBeforeFundingAndLateCredits() public {
        deploy();
        vm.expectRevert(RecoveryClaim.DestinationNotBound.selector);
        account.sweep();
        account.claim(OWNER, auth(OWNER));
        require(account.boundDestination() == OWNER);

        vm.deal(address(account), 32 ether);
        vm.prank(address(0xabcd));
        account.sweep();
        require(OWNER.balance == 32 ether);
        vm.deal(address(account), 1 ether);
        account.sweep();
        require(OWNER.balance == 33 ether && address(account).balance == 0);
    }

    function testRelayerCannotRedirectOrRebind() public {
        deploy();
        vm.deal(address(account), 2 ether);
        vm.expectRevert(RecoveryClaim.InvalidAuthorization.selector);
        account.claim(payable(address(this)), auth(OWNER));

        vm.prank(address(0xabcd));
        account.claim(OWNER, auth(OWNER));
        require(OWNER.balance == 2 ether);
        vm.expectRevert(RecoveryClaim.DestinationAlreadyBound.selector);
        account.claim(payable(address(this)), auth(address(this)));
    }

    function testProofMustCoverCredentialAndRecoveryAccount() public {
        deploy();
        vm.expectRevert(RecoveryClaim.InvalidAuthorization.selector);
        account.claim(OWNER, abi.encode(block.chainid, address(account), bytes32(0), OWNER));
        vm.expectRevert(RecoveryClaim.InvalidAuthorization.selector);
        account.claim(OWNER, abi.encode(block.chainid, address(0), CREDENTIALS, OWNER));
        vm.expectRevert(RecoveryClaim.InvalidAuthorization.selector);
        account.claim(OWNER, abi.encode(block.chainid + 1, address(account), CREDENTIALS, OWNER));
        require(account.boundDestination() == address(0));
    }

    function testInvalidDestinations() public {
        deploy();
        vm.expectRevert(RecoveryClaim.InvalidDestination.selector);
        account.claim(payable(address(0)), auth(address(0)));
        vm.expectRevert(RecoveryClaim.InvalidDestination.selector);
        account.claim(payable(address(account)), auth(address(account)));
    }

    function testRejectedTransferRollsBackAndCanRetryWithoutReentry() public {
        deploy();
        vm.deal(address(account), 2 ether);
        refuse = true;
        vm.expectRevert(RecoveryClaim.TransferFailed.selector);
        account.claim(payable(address(this)), auth(address(this)));
        require(account.boundDestination() == address(0) && address(account).balance == 2 ether);

        refuse = false;
        account.claim(payable(address(this)), auth(address(this)));
        require(sawBoundDestination && address(account).balance == 0);
    }

    receive() external payable {
        require(!refuse);
        sawBoundDestination = account.boundDestination() == address(this);
        (bool ok, bytes memory err) = address(account).call(abi.encodeCall(RecoveryClaim.sweep, ()));
        require(!ok && bytes4(err) == RecoveryClaim.ReentrantPayout.selector);
    }
}
