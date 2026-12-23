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
    EvmHeadSpecimen private specimen;

    function setUp() public {
        require(block.chainid == vm.envUint("EXPECTED_CHAIN_ID"), "wrong chain");
        specimen = new EvmHeadSpecimen(7, GENESIS);
    }

    function testDeployment() public view {
        require(specimen.seq() == 7, "genesis sequence");
        require(specimen.head() == GENESIS, "genesis head");
        require(specimen.authority() == address(this), "deployer");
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
}
