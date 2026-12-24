// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

import {EvmHeadSpecimen} from "../src/EvmHeadSpecimen.sol";

interface Vm {
    function envUint(string calldata name) external returns (uint256);
    function prank(address sender) external;
}

contract EvmHeadSpecimenTest {
    Vm private constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    bytes32 private constant GENESIS = bytes32(uint256(42));
    bytes32 private constant NEXT = bytes32(uint256(43));
    // The specimens' shared post-quantum successor (SLH-DSA-SHA2-128s,
    // SKAP specimen PQ-SUCCESSOR-SPECIMENS-AUTHORITY-01): the public
    // key bytes and the SHA-256 commitment the constructors bind.
    bytes private constant SUCCESSOR_PUBKEY =
        hex"888c2c2b9dc1857299a4958183385807901f1ba6c4882cd33068a4c585b5977a";
    bytes32 private constant SUCCESSOR_COMMITMENT =
        0x88b61e45ed9d2be98a2e44a6d09f64b2ddd03899f6798335a63f36411e432e61;
    EvmHeadSpecimen private specimen;

    function setUp() public {
        require(block.chainid == vm.envUint("EXPECTED_CHAIN_ID"), "wrong chain");
        specimen = new EvmHeadSpecimen(7, GENESIS, SUCCESSOR_COMMITMENT);
    }

    function testDeployment() public view {
        require(specimen.seq() == 7, "genesis sequence");
        require(specimen.head() == GENESIS, "genesis head");
        require(specimen.authority() == address(this), "deployer");
        require(specimen.successorCommitment() == SUCCESSOR_COMMITMENT, "commitment");
        require(specimen.rotations() == 0, "rotations");
        require(!specimen.migratedBySuccessor(), "migration flag");
    }

    function testExactSuccessor() public {
        specimen.advance(8, GENESIS, NEXT);
        require(specimen.seq() == 8, "sequence");
        require(specimen.head() == NEXT, "head");
        specimen.advance(9, NEXT, GENESIS);
        require(specimen.seq() == 9 && specimen.head() == GENESIS, "second successor");
    }

    function testSkippedSequenceRevertsWithoutChange() public {
        (bool success,) = address(specimen).call(
            abi.encodeCall(specimen.advance, (9, GENESIS, NEXT))
        );
        require(!success, "skip accepted");
        require(specimen.seq() == 7 && specimen.head() == GENESIS, "state changed");
    }

    function testWrongPreviousHeadRevertsWithoutChange() public {
        (bool success,) = address(specimen).call(
            abi.encodeCall(specimen.advance, (8, NEXT, NEXT))
        );
        require(!success, "wrong previous head accepted");
        require(specimen.seq() == 7 && specimen.head() == GENESIS, "state changed");
    }

    function testNonAuthorityRevertsWithoutChange() public {
        vm.prank(address(0xBEEF));
        (bool success,) = address(specimen).call(
            abi.encodeCall(specimen.advance, (8, GENESIS, NEXT))
        );
        require(!success, "non-authority accepted");
        require(specimen.seq() == 7 && specimen.head() == GENESIS, "state changed");
    }

    function testRotationHandsOverAuthority() public {
        specimen.rotateAuthority(address(0xCAFE));
        require(specimen.authority() == address(0xCAFE), "authority after rotation");
        require(specimen.rotations() == 1, "rotation count");
        require(!specimen.migratedBySuccessor(), "rotation is not a migration");
        (bool success,) = address(specimen).call(
            abi.encodeCall(specimen.advance, (8, GENESIS, NEXT))
        );
        require(!success, "old authority still advances");
        vm.prank(address(0xCAFE));
        specimen.advance(8, GENESIS, NEXT);
        require(specimen.seq() == 8 && specimen.head() == NEXT, "new authority advances");
    }

    function testNonAuthorityRotationReverts() public {
        vm.prank(address(0xBEEF));
        (bool success,) = address(specimen).call(
            abi.encodeCall(specimen.rotateAuthority, (address(0xBEEF)))
        );
        require(!success, "non-authority rotation accepted");
        require(specimen.authority() == address(this), "authority changed");
        require(specimen.rotations() == 0, "rotation counted");
    }

    function testSuccessorMigration() public {
        vm.prank(address(0xBEEF));
        specimen.migrateBySuccessor(SUCCESSOR_PUBKEY, address(0xD00D));
        require(specimen.authority() == address(0xD00D), "authority after migration");
        require(specimen.migratedBySuccessor(), "migration flag");
        require(specimen.rotations() == 1, "rotation count");
        vm.prank(address(0xD00D));
        specimen.advance(8, GENESIS, NEXT);
        require(specimen.seq() == 8 && specimen.head() == NEXT, "migrated authority advances");
    }

    function testSuccessorMigrationWrongPreimageReverts() public {
        bytes memory wrong = hex"000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f";
        (bool success,) = address(specimen).call(
            abi.encodeCall(specimen.migrateBySuccessor, (wrong, address(0xD00D)))
        );
        require(!success, "wrong preimage accepted");
        require(specimen.authority() == address(this), "authority changed");
        require(!specimen.migratedBySuccessor(), "migration flag set");
    }
}
