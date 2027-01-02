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
    function verifyWithdrawal(uint64 index, bytes32 credentials, address destination, bytes calldata proof)
        external
        pure
        override
        returns (bool)
    {
        return keccak256(proof) == keccak256(abi.encode(index, credentials, destination));
    }
}

contract RecoveryFactoryTest {
    RecoveryVm private constant vm = RecoveryVm(address(uint160(uint256(keccak256("hevm cheat code")))));
    uint64 private constant INDEX = 12345;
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
        account = RecoveryClaim(factory.getClaimAddress(INDEX, CREDENTIALS));
    }

    function auth(address destination) private pure returns (bytes memory) {
        return abi.encode(INDEX, CREDENTIALS, destination);
    }

    function deploy() private {
        require(factory.deployClaimContract(INDEX, CREDENTIALS) == address(account));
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
        require(account.validatorIndex() == INDEX);
        require(account.withdrawalCredentials() == CREDENTIALS);
        require(account.verifier() == verifier && factory.verifier() == verifier);
        require(account.boundDestination() == address(0));

        vm.prank(address(0xbbbb));
        deploy();
        require(address(account).balance == 32 ether);
        account.claim(OWNER, auth(OWNER));
        require(OWNER.balance == 32 ether);
    }

    function testAddressBindsValidatorAndCredential() public view {
        require(address(account) != factory.getClaimAddress(INDEX + 1, CREDENTIALS));
        require(address(account) != factory.getClaimAddress(INDEX, CREDENTIALS ^ bytes32(uint256(1))));
    }

    function testNonBlsCredentialRejected() public {
        bytes32 bad = bytes32(uint256(1) << 248) | CREDENTIALS;
        vm.expectRevert(RecoveryClaim.InvalidCredentialPrefix.selector);
        factory.deployClaimContract(INDEX, bad);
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

    function testProofMustCoverValidatorAndCredential() public {
        deploy();
        vm.expectRevert(RecoveryClaim.InvalidAuthorization.selector);
        account.claim(OWNER, abi.encode(INDEX + 1, CREDENTIALS, OWNER));
        vm.expectRevert(RecoveryClaim.InvalidAuthorization.selector);
        account.claim(OWNER, abi.encode(INDEX, bytes32(0), OWNER));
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
