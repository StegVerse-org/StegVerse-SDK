# EVM head specimen

This is a **research-grade, local-chain executed** specimen, not a standing
anchor or a public witness. The same Solidity source stores one head and
rejects updates unless the caller is the authority recorded at deployment,
the next sequence is exact, and the previous head matches. Only the
authority can advance a valid successor. (Authority gate cured on the
PR branch 2026-12-23: as first built, `advance` stored the authority but
never checked it; the check and its refusal test were added by the Muse
lane at the principal's direction, per the cure requirement posted on
this PR.)

The existing validation dispatcher runs the `evm-anchor-specimen.validate`
catalog group on pull requests and pushes affecting this directory. Its log is
the evidence: look for two matching clean-build hashes, then each chain ID's
deployed runtime bytecode hash and Foundry test results. The group fails if a
hash differs or a test fails. The five isolated Anvil instances use Ethereum
1, Base 8453, Polygon 137, Arbitrum One 42161 and BNB Chain 56 as local chain
IDs; they do not simulate the networks' other differences. Deployment uses
only an unlocked ephemeral local-instance account, with no external RPC.

The group pins Foundry v1.3.1 and Solidity 0.8.24, verifies their downloaded
Linux x86-64 release assets, builds twice, deploys to each local node, and
runs the same tests against each node. Locally it can be invoked from the
repository root with `python3 tools/tasks/run_catalog.py run --group evm-anchor-specimen.validate`.

**EVM-ANCHOR-SPECIMEN stage 2**, testnet deployment with faucet-funded
deployers per chain, remains outstanding and is not required for this local
specimen. No testnet or mainnet deployment is performed here.
