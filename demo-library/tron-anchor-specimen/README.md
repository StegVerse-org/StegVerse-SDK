# Tron anchor specimen

This is a **research-grade** specimen, not a standing anchor or a
public witness. It is the adapter case of the chain-native anchor
leg: the EVM anchor specimen's head contract carried through Tron's
own tooling (TronBox), with no change to the contract's logic. What
crosses is the discipline; what changes is the plumbing.

## The contract and the sameness check

`contracts/EvmHeadSpecimen.sol` is vendored **unchanged** from the
EVM specimen: state `seq`, `head`, `authority`; `advance` accepts
only a call from the recorded authority carrying the exact next
sequence and the matching previous head, and refuses every other
update. The validation group prints the vendored file's SHA-256
and, once the EVM specimen has landed, compares it against the EVM
specimen's file; a mismatch fails the group. Until then the run log
records the sameness check as PENDING, never as passed.

## Executed grade

The validation group (`tron-anchor-specimen.validate` in the
existing dispatcher catalog) establishes exactly this, and the
README claims no more:

- **Compile-verified under TronBox** 4.13.0 (tron-solc 0.8.24):
  `tronbox compile` produces the Tron artifact
  `build/contracts/EvmHeadSpecimen.json`, whose SHA-256 the run
  prints.
- **Unit-tested via TronBox's EVM test mode** (`tronbox test
  --evm`), TronBox's own local test route, against a local anvil
  instance started and destroyed by the run: deployment stores
  the genesis head; the exact successor advances; a skipped
  sequence, a non-matching prev, and a non-authority caller are
  each refused with state unchanged.
- **Not executed on TVM, and not deployed to any Tron network.**
  The EVM test mode executes EVM bytecode on the local instance;
  it is not a TVM execution, and this specimen does not present
  itself as one. Tron-network deployment, including the Nile
  testnet, is **stage 2** and remains outstanding, gated on a
  faucet-funded Nile deployer. No key material, secret, or wallet
  file appears in this project or its job; the one key in the EVM
  test configuration is anvil's published ephemeral test account,
  which controls nothing and exists only inside the job's local
  instance (see the comment in `tronbox-evm-config.js`).

## The Tron resource model (documentation)

On Tron, gas is replaced by two resources. **Bandwidth** pays for
the byte size of a transaction and is replenished daily per
account, by balance and by freezing TRX. **Energy** pays for
contract execution, step for step, and is obtained by freezing
TRX or paid for in TRX at execution. A deployment's energy scales
with the size of the bytecode stored; an `advance` call is a
small, fixed-shape execution, so its energy is small and roughly
constant per call, with the transaction's bandwidth charged on
its bytes. The anchor leg's operating cost on Tron is therefore
dominated by one deployment per chain and a small, predictable
energy charge per head advance, never by the size of the record
being anchored, because the chain stores only the 32-byte head.
These figures are stated as documentation of the model; this
specimen's run produces no Tron-network measurements, and none
are claimed.

## Reading the run's evidence

The dispatcher's log for the group is the evidence: the vendored
hash and the sameness line, the TronBox version banner, the five
test results, the Tron compile, and the artifact hash, closing
with the executed-grade line, which repeats the grade stated
above.

## Wave 3: authority rotation and the post-quantum successor

Added 2026-12-23 (assessment round 1 cure wave 3), carried through
the sameness rule: the vendored contract remains byte-identical to
the EVM specimen's, so the rotation and successor-migration surface
described in that specimen's README applies here unchanged, and the
TronBox suite covers both paths and their refusals in EVM mode. The
constructor now binds the specimens' shared successor commitment,
the SHA-256 of an SLH-DSA-SHA2-128s public key
(88b61e45ed9d2be98a2e44a6d09f64b2ddd03899f6798335a63f36411e432e61).

## v3 (cure round 2, 2026-12-24): the migration gate rebuilt

Assessment round 2 (finding R2-01) showed the wave-3 gate was
void: it accepted presentation of the successor PUBLIC key, a
published value, as proof. The vendored contract is now v3,
byte-identical to the EVM specimen's v3 under the sameness
rule, and its README carries the full design: a commit-reveal
gate over a sealed one-time migration secret (only its SHA-256
is bound, as `migrationKeyHash`), both commitments rotating on
use, and no function that accepts the public key. The TronBox
suite covers the round-2 attack (refused), the commit-reveal
migration, the replay refusal, and the off-terms refusal, in
EVM mode; the executed grade is unchanged — compile-verified
under TronBox, not executed on TVM, not deployed to any Tron
network.

## v4 (cure round 3, 2026-12-24): the moment-of-use cure

Assessment round 3 showed v3's commit-reveal was
front-runnable (the commit overwritable, ageless, the reveal
raceable). The vendored contract is now v4, byte-identical to
the EVM specimen's v4 under the sameness rule, and that
specimen's README carries the full design: a locking,
age-gated commit that also binds the hash of the successor's
SLH-DSA signature over the designation statement (PQ
MIGRATION RULE 03), a reveal that checks all three hash
bindings, and an `advance` that derives the head from the
record bytes on-chain. The TronBox suite (9 tests) covers
the overwrite refusal, the too-young refusal, the front-run
race (refused) and the verbatim copy (lands on the staged
authority), in EVM mode; the executed grade is unchanged —
compile-verified under TronBox, not executed on TVM, not
deployed to any Tron network.
