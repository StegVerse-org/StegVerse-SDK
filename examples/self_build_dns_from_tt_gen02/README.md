# SELF_BUILD_DNS_FROM_TT GEN 02 — the DNS stage, reproducibly

An SDK Demo Library entry, in the library's form: a claim in segment form.
An initial state, a final state, and the receipted crossings between them.
The replay is the verification; the claim is exactly as large as the segment
reaches, and no larger.

## What GEN 02 is

The cured generation of `SELF_BUILD_DNS_FROM_TT` (GEN 01, preserved as
filed in `examples/self_build_dns_from_tt/`). The claim, all eight
tables, the faced proof chain, and the combined-crossing trajectory are
GEN 01's, unchanged. The defect cured here is the one GEN 02 of the node,
app, browser, and OS entries cured there: this package bundles the node
generator, which minted the node's genesis identity from `os.urandom`.
A random root cascades through every later hash, so GEN 01's combined
birth could never be re-run to the same bytes, and GEN 01's replay could
not see it — it verified the packaged chains replay and conform, which a
random identity passes.

GEN 02 derives the bundled node's identity instead of minting it:

```
identity_binding = sha256(table_digest | birth act)
```

— the production StegNode derivation (StegVerse-Labs/StegNode). Measured
at the cure: the regenerated **app chain, browser chain, OS chain,
network chain, VM chain, cloud chain, and DNS chain are all
byte-identical to GEN 01's filed chains** (app head `f0955eec…`,
browser head `4eea1c56…`, OS head `9cbf6765…`, network head
`467145bc…`, VM head `87931b82…`, cloud head `d39d2e75…`, DNS head
`e47e05cb…`) — none of those levels carried the defect — and the
regenerated node chain differs from GEN 01's only through the cured
genesis identity and its cascade, same 8 entries, same trajectory.
`replay_segment.py` is extended with the gates GEN 01 lacked: the
combined birth is re-run from the packaged generators and all eight
produced chains must equal the packaged crossings chains **byte for
byte**. (A second, mechanical fix rides along: GEN 01's driver copied
the chains into `crossings/` without creating the directory, which
worked only inside the shipped package; GEN 02's driver creates its
output directory, so the birth re-runs from a bare copy of the package
files.)

One difference of lineage, stated plainly: the node generator bundled
here is the GEN 05 engine variant (declaration-layer table,
`replay_foreign`, UNREAD/CURRENT readability states), not the GEN
04-lineage generator cured in the earlier packages. The cure applied to
it is the same one-line derivation, in the same production form; nothing
else in the variant was touched.

## The claim

The DNS stage of the generation discipline — the last stage of the
ladder. A StegDNS is generated from the DNS transition table alone
(`generate_dns.py` + `dns_table_gen01.json`), the way each level below
it is generated from its own table: the StegCloud, StegVM, StegNetwork,
StegOS, StegBrowser, StegApp, and the StegNode (GEN 05). The eight
levels are derived separately and born together at the time of one
crossing.

A name is not an address owned and not a residence. It is a binding,
born by a registration that names the record it resolves to. A
resolution is a derivation at query time from the binding record, never
a cached answer carried past the record's move: when the bound record
moves, the name reads STALE, its resolutions SHADOWED, until
re-derivation. Between acts the name holds nothing; what stands is the
binding record.

## The segment

- **Initial state.** No DNS. The DNS table GEN 01 stands (digest in
  `segment.json`); the faced record is the SV-011 proof chain
  (`faced_proof_chain.jsonl`, a head-verified copy of SV-011/crossing).
- **The crossing.** Eight chains in `crossings/`, one crossing_id on
  all of them; the name is registered against the faced proof head,
  resolves by derivation, reads STALE when the bound record moves, and
  is re-derived CURRENT against the record as it now stands.
- **Final state.** All eight released. Between crossings, nothing is
  resident at any level.

The faced proof chain was read, never written.

## Verify it

```
python3 replay_segment.py
```

Standard library only, no network. The script replays the faced proof
chain and all eight packaged chains, checks every entry against its
table's rows, checks the DNS registration's binding to the faced head
and the shared crossing_id, checks the STALE → CURRENT re-derivation
with standing intact, then re-runs the combined birth from the packaged
generators in a temporary directory and requires all eight regenerated
chains to be byte-identical to the packaged ones. It prints
`DNS STAGE REPLAY: MATCH` only if all of it holds.
(`combined_crossing.py` re-runs the birth in place; `verify_stage.py`
is the same verifier as `replay_segment.py`.)

## Bounds

DNS stage only. With it the ladder stands complete — node, app,
browser, OS, network, VM, cloud, DNS — each stage its own segment, none
inheriting another's standing. The DNS faced a packaged copy of the
proof chain (head-verified); the live repo is SV-011/crossing.
Generator authorship bound stands as in SELF_BUILD_FROM_TT: authored by
a seat that has read the reference implementation; a blind-generator
re-run remains the stronger test and stays open.
