# SELF_BUILD_DNS_FROM_TT

The DNS stage of the generation discipline — the last stage of the ladder —
as an SDK Demo Library segment: a claim in segment form, an initial state, a
final state, and the receipted crossings between them. The replay is the
verification.

A StegDNS is generated from the DNS transition table alone
(`generate_dns.py` + `dns_table_gen01.json`), the way each level below it is
generated from its own table: the StegCloud, StegVM, StegNetwork, StegOS,
StegBrowser, StegApp, and the StegNode (GEN 05). The eight levels are derived
separately and born together at the time of one crossing.

A name is not an address owned and not a residence. It is a binding, born by
a registration that names the record it resolves to. A resolution is a
derivation at query time from the binding record, never a cached answer
carried past the record's move: when the bound record moves, the name reads
STALE, its resolutions SHADOWED, until re-derivation. Between acts the name
holds nothing; what stands is the binding record.

## Verify

```
python3 replay_segment.py      # verifies the packaged segment
python3 combined_crossing.py   # regenerates the combined birth
```

Standard library only, no network. Expected: `DNS STAGE REPLAY: MATCH`.

## Bounds

DNS stage only. With it the ladder stands complete — node, app, browser, OS,
network, VM, cloud, DNS — each stage its own segment, none inheriting
another's standing. The faced record is the SV-011 proof chain
(SV-011/crossing), read-only throughout.
