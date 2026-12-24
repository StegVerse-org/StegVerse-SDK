// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

/// @title EvmHeadSpecimen (v4)
/// A chain-native anchor head: a sequence number and the hash it
/// names, advanced only by the authority the record names, with
/// the head DERIVED on-chain from the record presented, never
/// accepted as a bare supplied value.
///
/// Authority lifecycle:
/// - rotateAuthority: the standing authority hands the role to a
///   new key, on the record (AuthorityRotated, rotations counted).
///   A rotation voids any staged migration commit (the commit
///   binds the rotation count), so a staged migration must be
///   re-staged after a rotation; the migration secret is not
///   exposed by a commit, so voiding costs nothing.
/// - migrateBySuccessor: the break-glass path, in two acts,
///   hardened after assessment round 3 (findings R3-01 /
///   NEW-GAP-R3-1 against v3):
///   * commitMigration stages ONE migration and locks: while a
///     commit is pending it cannot be overwritten by anyone.
///     The commit binds the migration secret, the new authority,
///     the next successor commitment, the next migration key
///     hash, the SHA-256 of the successor's SLH-DSA signature
///     over the designation statement, the chain id, this
///     contract, and the rotation count. The commit records
///     its block; a staged commit expires after a fixed span
///     and may then be cleared by anyone (clearing exposes
///     nothing and moves nothing).
///   * migrateBySuccessor may run only after a minimum commit
///     age. It reveals the secret and the successor's public
///     key and signature. The contract checks: sha256(secret)
///     against migrationKeyHash; sha256(pubkey) against
///     successorCommitment; sha256(signature) against the hash
///     bound in the staged commit; and the reveal against the
///     staged commit itself. The signature and pubkey are
///     emitted in an event so any reader can verify the
///     SLH-DSA signature over the designation statement
///     (PQ MIGRATION RULE 03) against the committed successor.
///     An observer who sees a pending reveal learns the secret
///     and the signature, and gains nothing: the signature
///     names the staged new authority, the commit that binds
///     it cannot be replaced, and copying the reveal verbatim
///     migrates to the staged authority, not the observer's.
///     After a migration both commitments rotate and the secret
///     is dead.
///   v2 accepted presentation of the successor PUBLIC key as
///   proof (round 2, R2-01: void). v3 gated on a one-time
///   secret in a commit-reveal whose commit anyone could
///   overwrite and whose reveal an observer could race
///   (round 3, R3-01: cured here). Presenting the public key
///   alone still proves nothing and opens nothing.
contract EvmHeadSpecimen {
    uint256 public seq;
    bytes32 public head;
    address public authority;
    bytes32 public successorCommitment;
    bytes32 public migrationKeyHash;
    bytes32 public pendingCommit;
    bytes32 public pendingSigHash;
    uint256 public pendingCommitBlock;
    uint256 public immutable minCommitAge;
    uint256 public immutable commitExpiry;
    uint256 public rotations;
    bool public migratedBySuccessor;

    event AuthorityRotated(
        address indexed previousAuthority,
        address indexed newAuthority,
        bool bySuccessor
    );
    event HeadAdvanced(uint256 seq, bytes32 head);
    event MigrationCommitted(bytes32 commit, bytes32 sigHash, uint256 blockNumber);
    event MigrationCommitCleared(bytes32 commit);
    event MigrationSignaturePublished(
        bytes successorPubkey,
        bytes successorSignature
    );

    constructor(
        uint256 genesisSeq,
        bytes32 genesisHead,
        bytes32 successorCommitment_,
        bytes32 migrationKeyHash_,
        uint256 minCommitAge_,
        uint256 commitExpiry_
    ) {
        require(successorCommitment_ != bytes32(0), "zero successor commitment");
        require(migrationKeyHash_ != bytes32(0), "zero migration key hash");
        require(commitExpiry_ > minCommitAge_, "expiry must exceed min age");
        seq = genesisSeq;
        head = genesisHead;
        authority = msg.sender;
        successorCommitment = successorCommitment_;
        migrationKeyHash = migrationKeyHash_;
        minCommitAge = minCommitAge_;
        commitExpiry = commitExpiry_;
    }

    /// Advance the head. The new head is DERIVED here from the
    /// record bytes presented; no caller-supplied hash is
    /// accepted (round 3, sdk_provenance).
    function advance(bytes calldata record) external {
        require(msg.sender == authority, "not authority");
        require(record.length != 0, "empty record");
        seq += 1;
        head = sha256(record);
        emit HeadAdvanced(seq, head);
    }

    function rotateAuthority(address newAuthority) external {
        require(msg.sender == authority, "not authority");
        require(newAuthority != address(0), "zero authority");
        emit AuthorityRotated(authority, newAuthority, false);
        authority = newAuthority;
        rotations += 1;
    }

    /// Stage one specific migration. While a commit is pending
    /// it cannot be overwritten by anyone. sigHash is the
    /// SHA-256 of the successor's SLH-DSA signature over the
    /// designation statement for exactly this migration
    /// (PQ MIGRATION RULE 03).
    function commitMigration(bytes32 commit, bytes32 sigHash) external {
        require(commit != bytes32(0), "empty commit");
        require(sigHash != bytes32(0), "empty signature hash");
        require(pendingCommit == bytes32(0), "migration already staged");
        pendingCommit = commit;
        pendingSigHash = sigHash;
        pendingCommitBlock = block.number;
        emit MigrationCommitted(commit, sigHash, block.number);
    }

    /// Clear an expired staged commit. Exposes nothing, moves
    /// nothing; a live commit cannot be cleared.
    function clearExpiredCommit() external {
        require(pendingCommit != bytes32(0), "no migration staged");
        require(
            block.number > pendingCommitBlock + commitExpiry,
            "commit not expired"
        );
        emit MigrationCommitCleared(pendingCommit);
        pendingCommit = bytes32(0);
        pendingSigHash = bytes32(0);
        pendingCommitBlock = 0;
    }

    function migrationCommitment(
        bytes32 migrationSecret,
        address newAuthority,
        bytes32 nextSuccessorCommitment,
        bytes32 nextMigrationKeyHash,
        bytes32 sigHash
    ) public view returns (bytes32) {
        return keccak256(
            abi.encode(
                migrationSecret,
                newAuthority,
                nextSuccessorCommitment,
                nextMigrationKeyHash,
                sigHash,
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
        bytes32 nextMigrationKeyHash,
        bytes calldata successorPubkey,
        bytes calldata successorSignature
    ) external {
        require(newAuthority != address(0), "zero authority");
        require(
            nextSuccessorCommitment != bytes32(0),
            "zero successor commitment"
        );
        require(nextMigrationKeyHash != bytes32(0), "zero migration key hash");
        require(pendingCommit != bytes32(0), "no migration staged");
        require(
            block.number >= pendingCommitBlock + minCommitAge,
            "commit too young"
        );
        require(
            sha256(abi.encodePacked(migrationSecret)) == migrationKeyHash,
            "migration secret mismatch"
        );
        require(
            sha256(successorPubkey) == successorCommitment,
            "successor pubkey mismatch"
        );
        require(
            sha256(successorSignature) == pendingSigHash,
            "signature hash mismatch"
        );
        require(
            migrationCommitment(
                migrationSecret,
                newAuthority,
                nextSuccessorCommitment,
                nextMigrationKeyHash,
                pendingSigHash
            ) == pendingCommit,
            "commit mismatch"
        );
        emit MigrationSignaturePublished(successorPubkey, successorSignature);
        emit AuthorityRotated(authority, newAuthority, true);
        authority = newAuthority;
        successorCommitment = nextSuccessorCommitment;
        migrationKeyHash = nextMigrationKeyHash;
        pendingCommit = bytes32(0);
        pendingSigHash = bytes32(0);
        pendingCommitBlock = 0;
        rotations += 1;
        migratedBySuccessor = true;
    }
}
