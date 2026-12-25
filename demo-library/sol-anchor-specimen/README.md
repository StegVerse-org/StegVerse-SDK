# Solana Anchor head specimen

This is **research grade**, not a standing anchor. A successful dispatcher run
gives it only **local-validator executed grade**. Devnet deployment is
outstanding as the separate SOL-ANCHOR-SPECIMEN stage 2; no devnet or mainnet
deployment is performed here.

The program has one `head` PDA. The first initializer chooses the genesis
sequence and 32-byte head and becomes its authority; this is not a trusted
genesis or a production authority-selection scheme. Only that signer can
advance it, and the program requires both the exact next u64 sequence and the
stored predecessor. Sequence overflow is refused. It does not validate the
meaning or provenance of a head.

The existing validation dispatcher selects `sol-anchor-specimen.validate` for
changes to this directory or the task catalog. Its pinned step installs Rust
1.94.0, Anchor 1.1.2 via AVM, and Solana CLI 3.1.10. It makes two clean builds
with the same generated program ID and locked dependencies, compares and prints
their SHA-256 hashes, starts a local validator, deploys to it, and runs the
tests. It creates disposable program and payer keypairs in a temporary
directory, funds the payer only from the local faucet, and deletes the directory
on exit. No deployer key is checked in or supplied as a secret.

For evidence, open the relevant commit's **Stable validator dispatcher** Actions
run and its `sol-anchor-specimen.validate` job. The log shows the two matching
hashes, the local deployment's program ID and `solana program show`, the test
results, and the catalog verdict. A successful run is a receipt for that
ephemeral local cluster, not a persistent public witness. Link that run on
issue #623 once it succeeds; the ID is regenerated for each run.

To run the same route locally from the repository root, use
`python3 tools/tasks/run_catalog.py run --group sol-anchor-specimen.validate`.
It installs the pinned tools and requires network access to their releases and
package registries. It binds the test validator to localhost on port 8899.

## Wave 3: authority rotation and the post-quantum successor

Added 2026-12-23 (assessment round 1 cure wave 3). `initialize` now
also binds a successor commitment: the SHA-256 of the specimens'
shared SLH-DSA-SHA2-128s successor public key
(88b61e45ed9d2be98a2e44a6d09f64b2ddd03899f6798335a63f36411e432e61;
the key itself is sealed in the SKAP Vault as
PQ-SUCCESSOR-SPECIMENS-AUTHORITY-01). Two instructions move the
authority, both recorded in the account itself (rotations counted):

- `rotate_authority` - the standing authority hands the role to a
  new key.
- `migrate_by_successor` - the break-glass path. Anyone may present
  the successor public key; if its SHA-256 matches the commitment,
  the named new authority takes over and the account stands marked
  `migrated_by_successor`. The full SLH-DSA signature over a
  migration statement is verified by the verifying party off-chain,
  the same split the anchor chains themselves use.

The test suite covers both paths and their refusals (wrong preimage
refused at error 6002, old authority refused after handover).

## v3 (cure round 2, 2026-12-24): the migration gate rebuilt

Assessment round 2 (finding R2-01) showed the wave-3 gate was
void: `migrate_by_successor` accepted presentation of the
successor PUBLIC key, a published value, as proof. v3 replaces
it, under PQ MIGRATION RULE 02: `initialize` additionally binds
`migration_key_hash`, the SHA-256 of a one-time migration
secret sealed in the SKAP Vault (SPECIMENS-MIGRATION-SECRET-
V3-01; hash 161b0942e9f5d749e079a4aceb70690a98d8dccc83d195f142bcab0a7c82fccc);
`commit_migration` stages one specific migration (SHA-256 over
the secret, the new authority, the next successor commitment,
the next migration key hash, the head account, and the
rotation count); `migrate_by_successor` reveals the secret,
checks it against both the key hash and the staged commitment,
and rotates both commitments on use. The successor commitment
now binds the v3 successor (PQ-SUCCESSOR-SPECIMENS-AUTHORITY-02;
31aefcd33e0b874a334e262e95ea14c2bf2c34635aedc3a5f5b5e9b4b473a9ab);
the v2 successor is burned for preimage gating. No instruction
accepts the public key. The test suite includes the round-2
attack (refused at error 6002), the unstaged refusal (6003),
the happy path, and the replay refusal.

Program id (R2-20): the source now binds a fixed program id,
AFWXNyDxUVeNjBeCg4JvtoyketFR5Z4wAEWFeFstHDuN, whose keypair is
sealed in the SKAP Vault as SPECIMENS-SOL-PROGRAM-V3, so the
published design has a stable identity. The validate run still
deploys under a run-local generated id — the sealed keypair is
not a CI secret — so run artifacts remain per-run, and the
run's printed program id is the local one, not the bound one.
That bound is stated here rather than hidden.

## v4 (cure round 3, 2026-12-24): the moment-of-use cure

Assessment round 3 showed v3's commit-reveal was
front-runnable. v4 rebuilds the path under PQ MIGRATION RULE
03, with slots in place of blocks: `commit_migration` also
binds the SHA-256 of the successor's SLH-DSA signature over
the designation statement, records its slot, and locks while
staged; `migrate_by_successor` counts only after a minimum
commit age and checks the secret, the successor public key
(against the successor commitment), and the signature
(against the staged hash) plus the recomputed commitment.
An observer of the reveal gains nothing: the staged new
authority is held in the account's state, so a copied reveal
executes the staged migration to the staged authority.
`advance` derives the head from the record bytes on-chain
(round 3, sdk_provenance), `initialize` may be called only
by the program's designated initializer (round 3, R3-14;
a specimen key derived from a fixed published test seed),
and zero values are refused in the migration and rotation
paths. The test suite carries the non-designated initializer
refusal (6011), the overwrite refusal (6006), the too-young
refusal (6005), the observer-reveal case, and the expired
commit clearing (6007 while live).
