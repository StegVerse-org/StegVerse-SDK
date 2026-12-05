# SDK Demo Library — SELF_BUILD_BROWSER_FROM_TT_GEN02

**Claim (segment form).** The browser stage: a StegBrowser generated from
the BROWSER transition table alone, combined with the StegApp and StegNode
from the stages below, the three born together at one crossing — the
browser presenting what the app derives from the SV-011 proof chain — and
all three released at the receipt. Three standings, three replays, one
crossing_id.

**Why a GEN 02.** The package bundled the GEN 01-lineage node generator, which minted the node genesis identity from `os.urandom`; the combined birth could never re-run to the same bytes. GEN 02 derives the identity (sha256 of table digest and birth act, the production StegNode derivation). Measured at the cure: the regenerated app chain and browser chain are byte-identical to GEN 01's; the node chain differs only through the cured genesis and its cascade. GEN 01 stands as filed.

**Run it.** `examples/self_build_browser_from_tt_gen02/` —
`python3 combined_crossing.py` regenerates the combined birth;
`python3 replay_segment.py` verifies the packaged segment and prints
`BROWSER STAGE REPLAY: MATCH`. Standard library only; no network.

**Bounds.** Browser stage only; no higher level inherits this standing.
The faced proof chain was read, never written.
