# SDK Demo Library — SELF_BUILD_FROM_TT_GEN02

**Claim (segment form).** GEN 01's claim, cured: a StegNode generated from
the transition table alone, with its genesis identity DERIVED from the table
digest and the birth act (sha256), never minted — so the generation
reproduces byte for byte on any surface. Initial state, no node under
GEN 03; final state, a node standing under GEN 04; the receipted crossings
between them are the two GEN 01 run trajectories regenerated under the cured
generator.

**Why a GEN 02.** The 2026-12-05 byte-regeneration test across the eight
stage packages found 15 of 16 chains byte-identical; the node genesis was
the one difference (a random `os.urandom` identity mint in the GEN 01
lineage generator), invisible to GEN 01's replay, which verified agreement
and conformance but not bytes. GEN 01 stands as filed; GEN 02 is the cure,
and its replay carries byte-identity gates GEN 01 lacked.

**Run it.** `examples/self_build_from_tt_gen02/` —
`python3 replay_segment.py` rebuilds both nodes from the packaged tables,
re-runs both cycles, replays the filed crossings, checks regenerated chains
byte-identical to the filed ones, and prints `SEGMENT REPLAY: MATCH`.
Standard library only; no network.

**Bounds.** First-blocks scope. Generator authored by a seat that has read
the reference implementation (it operates only on the table); a
blind-generator re-run remains open as the stronger test. No level of
capability above the node inherits this segment's standing. Production form
of the cured derivation: StegVerse-Labs/StegNode.
