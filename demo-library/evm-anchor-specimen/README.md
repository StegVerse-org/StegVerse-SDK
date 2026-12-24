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

## v3 (cure round 2, 2026-12-24): the migration gate rebuilt

Assessment round 2 (finding R2-01, converged on by four of five
assessors) showed the wave-3 gate was void: the successor public
key it accepted is a published value — it sits in the wave-3
manifest and in these test files — so anyone could present it
and name their own authority. The v2 contract above stands in
git history; the gate it describes must not be relied on.

v3 replaces it, under PQ MIGRATION RULE 02 (a migration is true
only when it proves possession of a secret):

- The constructor additionally binds `migrationKeyHash`: the
  SHA-256 of a one-time migration secret, sealed in the SKAP
  Vault as SPECIMENS-MIGRATION-SECRET-V3-01
  (161b0942e9f5d749e079a4aceb70690a98d8dccc83d195f142bcab0a7c82fccc).
  The successor commitment now binds the v3 successor
  (PQ-SUCCESSOR-SPECIMENS-AUTHORITY-02;
  31aefcd33e0b874a334e262e95ea14c2bf2c34635aedc3a5f5b5e9b4b473a9ab).
  The v2 successor is burned for preimage gating.
- `commitMigration` stages one specific migration: a keccak256
  commitment over the secret, the new authority, the next
  successor commitment, the next migration key hash, the chain
  id, the contract, and the rotation count.
- `migrateBySuccessor` reveals the secret and checks BOTH
  sha256(secret) against `migrationKeyHash` AND the reveal
  against the staged commitment; on success it moves the
  authority and rotates both commitments, so the same secret
  can never migrate twice.

There is no function that accepts the successor public key.
The Foundry suite includes the round-2 attack as a test —
presenting the published key as the secret, with a correctly
formed commit staged by the attacker — and it fails, along with
the unstaged, wrong-secret, off-terms, and replay cases.

## v4 (cure round 3, 2026-12-24): the moment-of-use cure

Assessment round 3 (findings R3-01 / NEW-GAP-R3-1, converged)
showed v3's commit-reveal was front-runnable: the commit could
be overwritten by anyone, carried no age, and the reveal put
the one-time secret in public data where an observer could
race it. v4 rebuilds the path under PQ MIGRATION RULE 03:

- `commitMigration` now also binds the SHA-256 of the
  successor's SLH-DSA signature over the designation
  statement, records its block, and locks: while a commit is
  staged, no second commit can be staged. An expired commit
  may be cleared by anyone; clearing exposes nothing.
- `migrateBySuccessor` counts only after a minimum commit
  age. It reveals the secret, the successor public key, and
  the successor signature together, and checks all three
  hash bindings (the secret; the pubkey against the
  successor commitment; the signature against the staged
  hash) plus the recomputed commitment. The signature and
  pubkey are emitted in an event so any reader can verify
  the SLH-DSA signature over the designation statement. An
  observer of the reveal gains nothing: the signature names
  the staged authority, the commit cannot be replaced, and a
  verbatim copy of the reveal migrates to the staged
  authority, not the copier's.
- `advance` no longer accepts a caller-supplied head: it
  takes the record bytes and derives the head on-chain
  (round 3, sdk_provenance).
- Zero commitments and a zero authority are refused, in the
  constructor and at migration.

The Foundry suite (12 tests) carries the round-3 attack as
tests: overwrite refused, too-young reveal refused,
race-reveal to the attacker's own authority refused, and the
verbatim copy landing on the staged authority.
