# SDK Demo Library — SELF_BUILD_DNS_FROM_TT_GEN02

**Claim (segment form).** The DNS stage — the last stage of the ladder:
a StegDNS generated from the DNS transition table alone, combined with
the seven levels below it (cloud, VM, network, OS, browser, app, and
the node from GEN 05), the eight born together at one crossing. A name
is registered against the SV-011 proof chain; it resolves by derivation
at query time; when the bound record moves, the name reads STALE with
its resolutions SHADOWED, and it is re-derived CURRENT against the
record as it now stands. Eight standings, eight replays, one
crossing_id.

**Why a GEN 02.** The package bundled the node generator, which minted
the node genesis identity from `os.urandom`; the combined birth could
never re-run to the same bytes. GEN 02 derives the identity (sha256 of
table digest and birth act, the production StegNode derivation).
Measured at the cure: the regenerated app, browser, OS, network, VM,
cloud, and DNS chains are byte-identical to GEN 01's; the node chain
differs only through the cured genesis and its cascade. GEN 01 stands
as filed.

**Run it.** `examples/self_build_dns_from_tt_gen02/` —
`python3 combined_crossing.py` regenerates the combined birth;
`python3 replay_segment.py` verifies the packaged segment and prints
`DNS STAGE REPLAY: MATCH`. Standard library only; no network.

**Bounds.** DNS stage only; it completes the ladder and no stage
inherits another's standing. The faced proof chain was read, never
written.
