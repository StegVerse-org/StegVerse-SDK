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
    // The specimens' v3 post-quantum successor (SLH-DSA-SHA2-128s,
    // SKAP specimen PQ-SUCCESSOR-SPECIMENS-AUTHORITY-02): only the
    // SHA-256 commitment is bound here. The v2 successor (-01) is
    // burned for preimage gating; its public key is published and
    // proves nothing under rule 02.
    bytes32 private constant SUCCESSOR_COMMITMENT =
        0x31aefcd33e0b874a334e262e95ea14c2bf2c34635aedc3a5f5b5e9b4b473a9ab;
    // The production migration key hash (sha256 of the sealed
    // one-time migration secret, SKAP SPECIMENS-MIGRATION-SECRET-
    // V3-01). The migration FLOW tests below deploy their own
    // instance with a test-local secret; this constant binds the
    // deployment test to the production parameters.
    bytes32 private constant MIGRATION_KEY_HASH =
        0x161b0942e9f5d749e079a4aceb70690a98d8dccc83d195f142bcab0a7c82fccc;
    // Test-local migration secret for the flow tests.
    bytes32 private constant TEST_SECRET =
        bytes32("stegverse v3 test migration key");
    bytes32 private constant TEST_NEXT_SECRET =
        bytes32("stegverse v3 test next key v2");
    bytes32 private constant NEXT_SUCCESSOR =
        bytes32(uint256(0xBEEF));
    EvmHeadSpecimen private specimen;

    function setUp() public {
        require(block.chainid == vm.envUint("EXPECTED_CHAIN_ID"), "wrong chain");
        specimen = new EvmHeadSpecimen(
            7, GENESIS, SUCCESSOR_COMMITMENT, MIGRATION_KEY_HASH
        );
    }

    function testDeployment() public view {
        require(specimen.seq() == 7, "genesis sequence");
        require(specimen.head() == GENESIS, "genesis head");
        require(specimen.authority() == address(this), "deployer");
        require(specimen.successorCommitment() == SUCCESSOR_COMMITMENT, "commitment");
        require(specimen.migrationKeyHash() == MIGRATION_KEY_HASH, "migration key hash");
        require(specimen.pendingCommit() == bytes32(0), "no staged migration");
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

    // ---- v3 migration gate (cure round 2, R2-01) ----

    function flowSpecimen() internal returns (EvmHeadSpecimen) {
        return new EvmHeadSpecimen(
            7,
            GENESIS,
            SUCCESSOR_COMMITMENT,
            sha256(abi.encodePacked(TEST_SECRET))
        );
    }

    /// The round-2 attack, exactly: the attacker holds the v2
    /// successor's PUBLISHED public key (and the v3 commitment is
    /// public too). There is no function that accepts a public
    /// key; presenting it as the migration secret fails the hash
    /// check, even with a correctly formed commit staged by the
    /// attacker for their own authority.
    function testPublishedKeyAttackFails() public {
        EvmHeadSpecimen s = flowSpecimen();
        bytes memory publishedPubkey =
            hex"888c2c2b9dc1857299a4958183385807901f1ba6c4882cd33068a4c585b5977a";
        bytes32 asSecret = bytes32(publishedPubkey);
        bytes32 commit = s.migrationCommitment(
            asSecret, address(0xD00D), NEXT_SUCCESSOR, bytes32(uint256(9))
        );
        vm.prank(address(0xBEEF));
        s.commitMigration(commit);
        vm.prank(address(0xBEEF));
        (bool success,) = address(s).call(
            abi.encodeCall(
                s.migrateBySuccessor,
                (asSecret, address(0xD00D), NEXT_SUCCESSOR, bytes32(uint256(9)))
            )
        );
        require(!success, "published-key migration accepted");
        require(s.authority() == address(this), "authority changed");
        require(!s.migratedBySuccessor(), "migration flag set");
    }

    function testMigrationWithoutCommitReverts() public {
        EvmHeadSpecimen s = flowSpecimen();
        (bool success,) = address(s).call(
            abi.encodeCall(
                s.migrateBySuccessor,
                (TEST_SECRET, address(0xD00D), NEXT_SUCCESSOR, sha256(abi.encodePacked(TEST_NEXT_SECRET)))
            )
        );
        require(!success, "unstaged migration accepted");
        require(s.authority() == address(this), "authority changed");
    }

    function testMigrationWrongSecretReverts() public {
        EvmHeadSpecimen s = flowSpecimen();
        bytes32 wrong = bytes32("not the migration secret.....");
        bytes32 commit = s.migrationCommitment(
            wrong, address(0xD00D), NEXT_SUCCESSOR, bytes32(uint256(9))
        );
        s.commitMigration(commit);
        (bool success,) = address(s).call(
            abi.encodeCall(
                s.migrateBySuccessor,
                (wrong, address(0xD00D), NEXT_SUCCESSOR, bytes32(uint256(9)))
            )
        );
        require(!success, "wrong-secret migration accepted");
        require(s.authority() == address(this), "authority changed");
    }

    /// The reveal must match the staged terms exactly: the right
    /// secret with a different new authority than committed fails.
    function testMigrationOffCommitTermsReverts() public {
        EvmHeadSpecimen s = flowSpecimen();
        bytes32 nextKeyHash = sha256(abi.encodePacked(TEST_NEXT_SECRET));
        bytes32 commit = s.migrationCommitment(
            TEST_SECRET, address(0xD00D), NEXT_SUCCESSOR, nextKeyHash
        );
        s.commitMigration(commit);
        (bool success,) = address(s).call(
            abi.encodeCall(
                s.migrateBySuccessor,
                (TEST_SECRET, address(0xE11E), NEXT_SUCCESSOR, nextKeyHash)
            )
        );
        require(!success, "off-terms migration accepted");
        require(s.authority() == address(this), "authority changed");
    }

    function testMigrationHappyPathAndReplayFails() public {
        EvmHeadSpecimen s = flowSpecimen();
        bytes32 nextKeyHash = sha256(abi.encodePacked(TEST_NEXT_SECRET));
        bytes32 commit = s.migrationCommitment(
            TEST_SECRET, address(0xD00D), NEXT_SUCCESSOR, nextKeyHash
        );
        // Anyone may stage; only the secret completes it.
        vm.prank(address(0xBEEF));
        s.commitMigration(commit);
        vm.prank(address(0xBEEF));
        s.migrateBySuccessor(
            TEST_SECRET, address(0xD00D), NEXT_SUCCESSOR, nextKeyHash
        );
        require(s.authority() == address(0xD00D), "authority after migration");
        require(s.migratedBySuccessor(), "migration flag");
        require(s.rotations() == 1, "rotation count");
        require(s.successorCommitment() == NEXT_SUCCESSOR, "successor rotated");
        require(s.migrationKeyHash() == nextKeyHash, "migration key rotated");
        require(s.pendingCommit() == bytes32(0), "commit consumed");
        vm.prank(address(0xD00D));
        s.advance(8, GENESIS, NEXT);
        require(s.seq() == 8 && s.head() == NEXT, "migrated authority advances");
        // Replay: the same secret can never migrate twice — the
        // key hash it must match has rotated away.
        bytes32 commit2 = s.migrationCommitment(
            TEST_SECRET, address(0xE11E), NEXT_SUCCESSOR, nextKeyHash
        );
        s.commitMigration(commit2);
        (bool success,) = address(s).call(
            abi.encodeCall(
                s.migrateBySuccessor,
                (TEST_SECRET, address(0xE11E), NEXT_SUCCESSOR, nextKeyHash)
            )
        );
        require(!success, "replayed migration accepted");
        require(s.authority() == address(0xD00D), "authority changed by replay");
    }
}
