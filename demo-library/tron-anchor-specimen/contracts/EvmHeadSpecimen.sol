// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

/// @title EvmHeadSpecimen
/// A chain-native anchor head: a sequence number and the hash it
/// names, advanced only by the exact successor, only by the
/// authority the record names.
///
/// Wave 3 adds the authority lifecycle the first generation lacked:
/// - rotateAuthority: the standing authority hands the role to a
///   new key, on the record (AuthorityRotated, rotations counted).
/// - migrateBySuccessor: the break-glass path. At construction the
///   contract binds successorCommitment, the SHA-256 of a
///   post-quantum (SLH-DSA-SHA2-128s) successor public key. Anyone
///   may present the successor public key itself; if its SHA-256
///   matches the commitment, the named new authority takes over
///   and the migration stands marked as successor-made. The full
///   SLH-DSA signature over a migration statement is verified by
///   the verifying party off-chain, the same split the anchor
///   chains themselves use: the chain carries the commitment and
///   the act; the proof is checked by whoever relies on it.
contract EvmHeadSpecimen {
    uint256 public seq;
    bytes32 public head;
    address public authority;
    bytes32 public successorCommitment;
    uint256 public rotations;
    bool public migratedBySuccessor;

    event AuthorityRotated(
        address indexed previousAuthority,
        address indexed newAuthority,
        bool bySuccessor
    );

    constructor(
        uint256 genesisSeq,
        bytes32 genesisHead,
        bytes32 successorCommitment_
    ) {
        seq = genesisSeq;
        head = genesisHead;
        authority = msg.sender;
        successorCommitment = successorCommitment_;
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

    function migrateBySuccessor(
        bytes calldata successorPubkey,
        address newAuthority
    ) external {
        require(newAuthority != address(0), "zero authority");
        require(
            sha256(successorPubkey) == successorCommitment,
            "successor preimage mismatch"
        );
        emit AuthorityRotated(authority, newAuthority, true);
        authority = newAuthority;
        rotations += 1;
        migratedBySuccessor = true;
    }
}
