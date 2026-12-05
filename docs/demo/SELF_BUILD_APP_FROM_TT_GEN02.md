# SDK Demo Library — SELF_BUILD_APP_FROM_TT_GEN02

**Claim (segment form).** The app stage of the generation discipline: a
StegApp generated from the APP transition table alone, combined with a
StegNode generated from its GEN 04 table, and the two born together at the
time of one crossing — the app deriving the SV-011 Entity's face from its
proof chain (SV-011/crossing) inside the same act in which the node
crosses — and both released at the crossing's receipt.

**Why a GEN 02.** The package bundled the GEN 01-lineage node generator, which minted the node genesis identity from `os.urandom`; the combined birth could never re-run to the same bytes. GEN 02 derives the identity (sha256 of table digest and birth act, the production StegNode derivation). Measured at the cure: the regenerated app chain is byte-identical to GEN 01’s; the node chain differs only through the cured genesis and its cascade. GEN 01 stands as filed.

**Run it.** `examples/self_build_app_from_tt_gen02/` —
`python3 combined_crossing.py` regenerates the combined birth;
`python3 replay_segment.py` verifies the packaged segment and prints
`APP STAGE REPLAY: MATCH`. Standard library only; no network.

**Bounds.** App stage only; no higher level inherits this segment's
standing. The faced proof chain was read, never written. Generator
authorship bound as in SELF_BUILD_FROM_TT.
