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

## Wave 3: authority rotation and the post-quantum successor

Added 2026-12-23 (assessment round 1 cure wave 3). The constructor now
also binds a successor commitment: the SHA-256 of the specimens'
shared SLH-DSA-SHA2-128s successor public key
(88b61e45ed9d2be98a2e44a6d09f64b2ddd03899f6798335a63f36411e432e61;
the key itself is sealed in the SKAP Vault as
PQ-SUCCESSOR-SPECIMENS-AUTHORITY-01). Two paths move the authority,
both on the record:

- `rotateAuthority` - the standing authority hands the role to a new
  key; the rotation is counted and emitted.
- `migrateBySuccessor` - the break-glass path. Anyone may present the
  successor public key; if its SHA-256 matches the commitment, the
  named new authority takes over and the account stands marked
  `migratedBySuccessor`. The full SLH-DSA signature over a migration
  statement is verified by the verifying party off-chain, the same
  split the anchor chains themselves use.

The Foundry suite covers both paths and their refusals (wrong
preimage, non-authority rotation, old authority after handover).
