# SELF_BUILD_DNS_FROM_TT

The DNS stage of the generation discipline — the last stage of the ladder —
filed as an SDK Demo Library segment: an initial state, a final state, and
the receipted crossings between them. The replay is the verification.

**Claim.** A StegDNS generated from the DNS transition table alone, combined
with the seven levels below it (cloud, VM, network, OS, browser, app, and the
node from GEN 05), the eight derived separately and born together at one
crossing. A name is registered against the SV-011 proof chain; it resolves by
derivation at query time; when the bound record moves, the name reads STALE
with its resolutions SHADOWED, and it is re-derived CURRENT against the
record as it now stands. Its standing is taken by replay of the record it
names.

A name is not an address owned and not a residence: it is a binding. Between
acts it holds nothing; what stands is the binding record.

**Verify.** In `examples/self_build_dns_from_tt/`:
`python3 replay_segment.py` verifies the packaged segment (expected:
`DNS STAGE REPLAY: MATCH`); `python3 combined_crossing.py` regenerates the
combined birth. Standard library only, no network.

**Bounds.** DNS stage only. With it the ladder stands complete: node, app,
browser, OS, network, VM, cloud, DNS — each stage its own experiment, none
inheriting another's standing. The DNS table
(sha256:155023ee17f4f3953dbb711368ef043cd48ec2eee0b5bf9fc4f7fbcbe9e1c1d6) was
born with the GEN 05 declaration layer in force. The faced record is the
SV-011 proof chain, read-only throughout.
