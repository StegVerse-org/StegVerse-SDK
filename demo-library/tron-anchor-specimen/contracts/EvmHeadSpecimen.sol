// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

/// @title EvmHeadSpecimen
/// A chain-native anchor head: a sequence number and the hash it
/// names, advanced only by the exact successor, only by the
/// authority the record names.
///
/// The authority lifecycle:
/// - rotateAuthority: the standing authority hands the role to a
///   new key, on the record (AuthorityRotated, rotations counted).
/// - migrateBySuccessor: the break-glass path, in two acts.
///   commitMigration stages a commitment to one specific
///   migration: keccak256 over the migration secret, the new
///   authority, the next successor commitment, the next
///   migration key hash, the chain id, this contract, and the
///   current rotation count. migrateBySuccessor then reveals
///   the secret: the call checks sha256(secret) against
///   migrationKeyHash AND the reveal against the staged
///   commitment, moves the authority, and rotates BOTH
///   commitments, so the same secret can never migrate twice.
///
/// v3 replaces the v2 gate after assessment round 2 (finding
/// R2-01): v2 accepted presentation of the successor PUBLIC key,
/// a published value, as proof — anyone could present it and
/// name their own authority. Under PQ MIGRATION RULE 02 a
/// migration is true only when it proves possession of a
/// secret: here, the sealed one-time migration secret whose
/// SHA-256 the contract binds from construction. The successor
/// commitment still binds the SLH-DSA successor public key's
/// hash; the successor designates migrations by signing their
/// statements (verified by whoever relies on them, against the
/// anchored commitment), and the on-chain gate is the
/// commit-reveal of the secret sealed alongside it. Presenting
/// the public key now proves nothing and opens nothing: there
/// is no function that accepts it.
contract EvmHeadSpecimen {
    uint256 public seq;
    bytes32 public head;
    address public authority;
    bytes32 public successorCommitment;
    bytes32 public migrationKeyHash;
    bytes32 public pendingCommit;
    uint256 public rotations;
    bool public migratedBySuccessor;

    event AuthorityRotated(
        address indexed previousAuthority,
        address indexed newAuthority,
        bool bySuccessor
    );
    event MigrationCommitted(bytes32 commit);

    constructor(
        uint256 genesisSeq,
        bytes32 genesisHead,
        bytes32 successorCommitment_,
        bytes32 migrationKeyHash_
    ) {
        seq = genesisSeq;
        head = genesisHead;
        authority = msg.sender;
        successorCommitment = successorCommitment_;
        migrationKeyHash = migrationKeyHash_;
    }

    function advance(uint256 nextSeq, bytes32 prev, bytes32 newHead)
        external
    {
        require(msg.sender == authority, "not authority");
        require(nextSeq == seq + 1, "non-sequential");
        require(prev == head, "previous head mismatch");
        seq = nextSeq;
        head = newHead;
    }

    function rotateAuthority(address newAuthority) external {
        require(msg.sender == authority, "not authority");
        require(newAuthority != address(0), "zero authority");
        emit AuthorityRotated(authority, newAuthority, false);
        authority = newAuthority;
        rotations += 1;
    }

    /// Stage one specific migration. Anyone may stage; only the
    /// holder of the migration secret can complete it, and only
    /// with exactly the staged terms.
    function commitMigration(bytes32 commit) external {
        require(commit != bytes32(0), "empty commit");
        pendingCommit = commit;
        emit MigrationCommitted(commit);
    }

    function migrationCommitment(
        bytes32 migrationSecret,
        address newAuthority,
        bytes32 nextSuccessorCommitment,
        bytes32 nextMigrationKeyHash
    ) public view returns (bytes32) {
        return keccak256(
            abi.encode(
                migrationSecret,
                newAuthority,
                nextSuccessorCommitment,
                nextMigrationKeyHash,
                block.chainid,
                address(this),
                rotations
            )
        );
    }

    function migrateBySuccessor(
        bytes32 migrationSecret,
        address newAuthority,
        bytes32 nextSuccessorCommitment,
        bytes32 nextMigrationKeyHash
    ) external {
        require(newAuthority != address(0), "zero authority");
        require(pendingCommit != bytes32(0), "no migration staged");
        require(
            sha256(abi.encodePacked(migrationSecret)) ==
                migrationKeyHash,
            "migration secret mismatch"
        );
        require(
            migrationCommitment(
                migrationSecret,
                newAuthority,
                nextSuccessorCommitment,
                nextMigrationKeyHash
            ) == pendingCommit,
            "commit mismatch"
        );
        emit AuthorityRotated(authority, newAuthority, true);
        authority = newAuthority;
        successorCommitment = nextSuccessorCommitment;
        migrationKeyHash = nextMigrationKeyHash;
        pendingCommit = bytes32(0);
        rotations += 1;
        migratedBySuccessor = true;
    }
}
