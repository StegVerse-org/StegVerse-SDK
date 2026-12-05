# SELF_BUILD_FROM_TT GEN 02 — a node generated from the transition table, reproducibly

An SDK Demo Library entry, in the library's form: a claim in segment form.
An initial state, a final state, and the receipted crossings between them.
The replay is the verification; the claim is exactly as large as the segment
reaches, and no larger.

## What GEN 02 is

The cured generation of `SELF_BUILD_FROM_TT` (GEN 01, preserved as filed in
`examples/self_build_from_tt/`). The claim, the tables (GEN 03 / GEN 04), and
the two run trajectories are GEN 01's, unchanged. One thing was defective in
GEN 01 and is cured here:

GEN 01's generator minted the node's genesis identity from `os.urandom` — a
random mint. A byte-regeneration test across the eight stage packages
(2026-12-05) found 15 of 16 chains byte-identical on regeneration; the node
genesis was the one difference, in every package that carried the lineage
generator, and it cascaded through every later hash. GEN 01's own replay
could not see it: it verified replay agreement and row conformance, which a
random identity passes. Reproducibility is a byte property, and GEN 01's
segment did not have it.

GEN 02 derives the identity instead of minting it:

```
identity_binding = sha256(table_digest | birth act)
```

— the production StegNode derivation (StegVerse-Labs/StegNode). The same act
under the same table re-materializes the same node, byte for byte, on any
surface. The two crossings chains in this package are the GEN 01 run
trajectories regenerated under the cured generator, and `replay_segment.py`
is extended with the gates GEN 01 lacked: a regenerated chain must equal the
filed crossings chain **byte for byte**, for both runs, or the replay prints
NON_MATCH.

## The claim

A StegNode can be generated from the transition table alone — the table
carried as data inside the node, every act executed by looking up its row,
an act with no row refused. Where the table cannot carry the trajectory, the
failure names a gap in the language, and the language extends by a new
generation. GEN 02 adds: the generated node's identity is a derivation from
the table and its birth act, so the generation itself is reproducible.

## The segment

- **Initial state.** No node. The governing record is the GEN 03 transition
  table (five aspects, eleven rows; digest in `segment.json`).
- **Crossing 1 (run 02 trajectory).** A node generated from GEN 03 ran its
  cycle: genesis, ingress, a crossing the door denied — and then the
  trajectory stopped. GEN 03 declares HELD a terminal with no exit row, so
  the held crossing could never be re-presented. The trajectory ended at
  CROSSING = HELD. Gap named: G-3.
- **The language extends.** GEN 04 adds the two HELD exits — re-presentation
  admitted, or withdrawal by the assertor — with every GEN 03 row unchanged.
- **Crossing 2 (run 03 trajectory).** The node regenerated from GEN 04 ran
  the same cycle, and the held crossing completed: HELD → OUTSIDE. The node
  reached STANDING, by replay of its own chain, and released.
- **Final state.** GEN 04 stands as the governing record; the node's final
  aspect tuple is recorded in `segment.json`.

## Verify it

```
python3 replay_segment.py
```

Standard library only, no network. The script rebuilds both nodes from the
packaged tables in a temporary directory, re-runs both cycles (including the
refusals), replays the two filed run chains in `crossings/`, checks every
chain entry against its table's rows, and checks the regenerated chains are
byte-identical to the filed ones. It prints `SEGMENT REPLAY: MATCH` only if
all of it holds.

## Bounds

First-blocks scope: this segment covers StegNode. The generator was authored
by a seat that has read the reference implementation; it operates only on
the table, and a blind-generator re-run remains the stronger test and stays
open — GEN 02 does not discharge it. Each level of capability above the
node — app, browser, OS, network, VM, cloud, DNS — is generated from its
governing elements as its own experiment; no level inherits this segment's
standing.

The GEN 01 runs were filed as positions on Sandbox matter
SELF-BUILD-FROM-RENDERING-001, with run records in the Ecosystem KV
coordination folder. GEN 02's cure and verdict are paired on
StegVerse-Labs/.github #3477.
