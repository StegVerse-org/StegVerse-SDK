# SDK Demo Library — SELF_BUILD_OS_FROM_TT_GEN02

**Claim (segment form).** The OS stage: a StegOS generated from the OS
transition table alone, combined with the StegBrowser, StegApp, and
StegNode from the stages below, the four born together at one crossing —
the OS booting to host the act and dispatching its crossing — and all
four released at the receipt. Four standings, four replays, one
crossing_id.

**Why a GEN 02.** The package bundled the GEN 01-lineage node generator, which minted the node genesis identity from `os.urandom`; the combined birth could never re-run to the same bytes. GEN 02 derives the identity (sha256 of table digest and birth act, the production StegNode derivation). Measured at the cure: the regenerated app chain, browser chain, and OS chain are byte-identical to GEN 01's; the node chain differs only through the cured genesis and its cascade. GEN 01 stands as filed.

**Run it.** `examples/self_build_os_from_tt_gen02/` —
`python3 combined_crossing.py` regenerates the combined birth;
`python3 replay_segment.py` verifies the packaged segment and prints
`OS STAGE REPLAY: MATCH`. Standard library only; no network.

**Bounds.** OS stage only; no higher level inherits this standing.
The faced proof chain was read, never written.
