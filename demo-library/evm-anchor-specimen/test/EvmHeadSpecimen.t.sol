// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

import {EvmHeadSpecimen} from "../src/EvmHeadSpecimen.sol";

interface Vm {
    function envUint(string calldata name) external returns (uint256);
    function prank(address sender) external;
    function roll(uint256 newHeight) external;
}

/// v4 mechanics suite (dependency-free, same form as v3's).
/// The successor pubkey and SLH-DSA signature in the flow tests
/// are STAND-IN bytes of the right shape: the contract enforces
/// the hash bindings (sha256(pubkey) == commitment, sha256(sig)
/// == staged sigHash), and these tests prove the bindings and
/// the attack failures. The REAL successor signature over the
/// REAL designation statement is verified by the Python fixture
/// driver and the anvil rehearsal with the sealed material
/// (cure round 3, wave A).
contract EvmHeadSpecimenTest {
    Vm private constant vm =
        Vm(address(uint160(uint256(keccak256("hevm cheat code")))));

    // Production parameters (deployment test binds them):
    // SLH-DSA successor PQ-SUCCESSOR-SPECIMENS-AUTHORITY-02,
    // only its SHA-256 commitment; and the sha256 of the sealed
    // one-time migration secret SPECIMENS-MIGRATION-SECRET-V3-01.
    bytes32 private constant SUCCESSOR_COMMITMENT =
        0x31aefcd33e0b874a334e262e95ea14c2bf2c34635aedc3a5f5b5e9b4b473a9ab;
    bytes32 private constant MIGRATION_KEY_HASH =
        0x161b0942e9f5d749e079a4aceb70690a98d8dccc83d195f142bcab0a7c82fccc;

    uint256 private constant MIN_AGE = 5;
    uint256 private constant EXPIRY = 100;

    address private constant ATTACKER = address(0xA77AC6);
    address private constant NEW_AUTH =
        address(0x1111111111111111111111111111111111111111);

    // Test-local flow material.
    bytes32 private constant TEST_SECRET =
        bytes32("stegverse v4 test migration key");
    bytes32 private constant NEXT_SUCCESSOR =
        sha256("V4-REHEARSAL-NEXT-SUCCESSOR");
    bytes32 private constant NEXT_KEY_HASH =
        sha256("V4-REHEARSAL-NEXT-MIGRATION-SECRET");

    EvmHeadSpecimen private prod;
    EvmHeadSpecimen private spec;
    bytes private succPub;
    bytes private sigBytes;
    bytes32 private sigHash;

    function setUp() public {
        require(block.chainid == vm.envUint("EXPECTED_CHAIN_ID"), "wrong chain");
        prod = new EvmHeadSpecimen(
            0, sha256("genesis"), SUCCESSOR_COMMITMENT,
            MIGRATION_KEY_HASH, MIN_AGE, EXPIRY
        );
        bytes memory pub32 = new bytes(32);
        for (uint256 i = 0; i < 32; i++) pub32[i] = bytes1(uint8(i + 1));
        succPub = pub32;
        sigBytes = bytes("v4-test-slh-dsa-signature-bytes");
        sigHash = sha256(sigBytes);
        spec = new EvmHeadSpecimen(
            0, sha256("genesis"), sha256(pub32),
            sha256(abi.encodePacked(TEST_SECRET)), MIN_AGE, EXPIRY
        );
    }

    function testDeploymentBindsProductionParameters() public view {
        require(prod.successorCommitment() == SUCCESSOR_COMMITMENT, "commitment");
        require(prod.migrationKeyHash() == MIGRATION_KEY_HASH, "key hash");
        require(prod.minCommitAge() == MIN_AGE, "min age");
        require(prod.commitExpiry() == EXPIRY, "expiry");
        require(prod.pendingCommit() == bytes32(0), "staged");
    }

    function testAdvanceDerivesHead() public {
        bytes memory rec = bytes("a record to anchor");
        spec.advance(rec);
        require(spec.seq() == 1, "seq");
        require(spec.head() == sha256(rec), "derived head");
    }

    function testAdvanceRejectsNonAuthority() public {
        vm.prank(ATTACKER);
        (bool ok,) = address(spec).call(
            abi.encodeCall(spec.advance, (bytes("x")))
        );
        require(!ok, "non-authority advance accepted");
        require(spec.seq() == 0, "state changed");
    }

    function _stage() internal returns (bytes32 commit) {
        commit = spec.migrationCommitment(
            TEST_SECRET, NEW_AUTH, NEXT_SUCCESSOR, NEXT_KEY_HASH, sigHash
        );
        spec.commitMigration(commit, sigHash);
    }

    function testMigrationHappyPath() public {
        _stage();
        vm.roll(block.number + MIN_AGE);
        spec.migrateBySuccessor(
            TEST_SECRET, NEW_AUTH, NEXT_SUCCESSOR, NEXT_KEY_HASH,
            succPub, sigBytes
        );
        require(spec.authority() == NEW_AUTH, "authority");
        require(spec.successorCommitment() == NEXT_SUCCESSOR, "next succ");
        require(spec.migrationKeyHash() == NEXT_KEY_HASH, "next key");
        require(spec.migratedBySuccessor(), "flag");
        require(spec.pendingCommit() == bytes32(0), "pending cleared");
    }

    function testCommitCannotBeOverwritten() public {
        _stage();
        vm.prank(ATTACKER);
        (bool ok,) = address(spec).call(
            abi.encodeCall(
                spec.commitMigration, (sha256("attacker"), sha256("x"))
            )
        );
        require(!ok, "overwrite accepted");
    }

    function testRevealTooYoungReverts() public {
        _stage();
        (bool ok,) = address(spec).call(
            abi.encodeCall(
                spec.migrateBySuccessor,
                (TEST_SECRET, NEW_AUTH, NEXT_SUCCESSOR, NEXT_KEY_HASH,
                 succPub, sigBytes)
            )
        );
        require(!ok, "young reveal accepted");
        require(spec.authority() == address(this), "authority moved");
    }

    /// The round-3 attack, both halves: the observer of a pending
    /// reveal tries (a) racing a migration to THEIR authority with
    /// the observed secret and signature, and (b) overwriting the
    /// staged commit. Both fail. A verbatim copy of the reveal
    /// succeeds only into the staged authority.
    function testFrontRunRaceFails() public {
        _stage();
        vm.roll(block.number + MIN_AGE);
        vm.prank(ATTACKER);
        (bool ok,) = address(spec).call(
            abi.encodeCall(
                spec.migrateBySuccessor,
                (TEST_SECRET, ATTACKER, NEXT_SUCCESSOR, NEXT_KEY_HASH,
                 succPub, sigBytes)
            )
        );
        require(!ok, "race-reveal to attacker accepted");
        vm.prank(ATTACKER);
        spec.migrateBySuccessor(
            TEST_SECRET, NEW_AUTH, NEXT_SUCCESSOR, NEXT_KEY_HASH,
            succPub, sigBytes
        );
        require(spec.authority() == NEW_AUTH, "verbatim copy destination");
        require(spec.authority() != ATTACKER, "attacker gained authority");
    }

    function testPublishedKeyAttackFails() public {
        _stage();
        vm.roll(block.number + MIN_AGE);
        (bool ok1,) = address(spec).call(
            abi.encodeCall(
                spec.migrateBySuccessor,
                (bytes32("wrong"), NEW_AUTH, NEXT_SUCCESSOR,
                 NEXT_KEY_HASH, succPub, sigBytes)
            )
        );
        require(!ok1, "wrong secret accepted");
        (bool ok2,) = address(spec).call(
            abi.encodeCall(
                spec.migrateBySuccessor,
                (TEST_SECRET, NEW_AUTH, NEXT_SUCCESSOR, NEXT_KEY_HASH,
                 succPub, bytes("forged signature"))
            )
        );
        require(!ok2, "forged signature accepted");
    }

    function testSecretCannotMigrateTwice() public {
        _stage();
        vm.roll(block.number + MIN_AGE);
        spec.migrateBySuccessor(
            TEST_SECRET, NEW_AUTH, NEXT_SUCCESSOR, NEXT_KEY_HASH,
            succPub, sigBytes
        );
        vm.prank(NEW_AUTH);
        (bool ok,) = address(spec).call(
            abi.encodeCall(
                spec.migrateBySuccessor,
                (TEST_SECRET, ATTACKER, NEXT_SUCCESSOR, NEXT_KEY_HASH,
                 succPub, sigBytes)
            )
        );
        require(!ok, "second migration with dead secret accepted");
    }

    function testExpiredCommitClearable() public {
        _stage();
        (bool ok1,) = address(spec).call(
            abi.encodeCall(spec.clearExpiredCommit, ())
        );
        require(!ok1, "live commit cleared");
        vm.roll(block.number + EXPIRY + 1);
        spec.clearExpiredCommit();
        require(spec.pendingCommit() == bytes32(0), "not cleared");
        _stage();
        require(spec.pendingCommit() != bytes32(0), "restage failed");
    }

    function testRotationVoidsStagedCommit() public {
        _stage();
        spec.rotateAuthority(address(0x2222));
        vm.roll(block.number + MIN_AGE);
        vm.prank(address(0x2222));
        (bool ok,) = address(spec).call(
            abi.encodeCall(
                spec.migrateBySuccessor,
                (TEST_SECRET, NEW_AUTH, NEXT_SUCCESSOR, NEXT_KEY_HASH,
                 succPub, sigBytes)
            )
        );
        require(!ok, "reveal against voided commit accepted");
    }

    function testZeroValuesRejected() public {
        (bool ok1,) = address(this).call(
            abi.encodeCall(
                this.deployZero, (bytes32(0), MIGRATION_KEY_HASH)
            )
        );
        require(!ok1, "zero successor commitment deployed");
        (bool ok2,) = address(this).call(
            abi.encodeCall(
                this.deployZero, (SUCCESSOR_COMMITMENT, bytes32(0))
            )
        );
        require(!ok2, "zero migration key hash deployed");
        _stage();
        vm.roll(block.number + MIN_AGE);
        (bool ok3,) = address(spec).call(
            abi.encodeCall(
                spec.migrateBySuccessor,
                (TEST_SECRET, NEW_AUTH, bytes32(0), NEXT_KEY_HASH,
                 succPub, sigBytes)
            )
        );
        require(!ok3, "zero next successor accepted");
    }

    function deployZero(bytes32 succ, bytes32 keyHash) external {
        new EvmHeadSpecimen(0, bytes32(0), succ, keyHash, MIN_AGE, EXPIRY);
    }
}
