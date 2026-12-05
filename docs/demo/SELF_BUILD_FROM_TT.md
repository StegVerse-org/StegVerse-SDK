# SDK Demo Library — SELF_BUILD_FROM_TT

**Claim (segment form).** A StegNode generated from the transition table
alone: initial state, no node under GEN 03; final state, a node standing
under GEN 04; the receipted crossings between them are the two filed run
chains. The replay is the verification.

**The segment in one line.** GEN 03's table generated a node whose denied
crossing could never complete — the trajectory ended HELD, naming gap G-3 —
and GEN 04, the language extended by exactly that gap, generated a node
whose held crossing completed and which reached standing by replay.

**Run it.** `examples/self_build_from_tt/` — `python3 replay_segment.py`
rebuilds both nodes from the packaged tables, re-runs both cycles, replays
the filed crossings, and prints `SEGMENT REPLAY: MATCH`. Standard library
only; no network.

**Bounds.** First-blocks scope. Generator authored by a seat that has read
the reference implementation (it operates only on the table); a
blind-generator re-run remains open as the stronger test. No level of
capability above the node inherits this segment's standing.
