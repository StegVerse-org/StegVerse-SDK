// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

contract EvmHeadSpecimen {
    uint256 public seq;
    bytes32 public head;
    address public authority;

    constructor(uint256 genesisSeq, bytes32 genesisHead) {
        seq = genesisSeq;
        head = genesisHead;
        authority = msg.sender;
    }

    function advance(uint256 nextSeq, bytes32 prev, bytes32 newHead) external {
        require(msg.sender == authority, "not authority");
        require(nextSeq == seq + 1, "non-sequential");
        require(prev == head, "previous head mismatch");
        seq = nextSeq;
        head = newHead;
    }
}
