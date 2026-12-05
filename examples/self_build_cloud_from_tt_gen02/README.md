# SELF_BUILD_CLOUD_FROM_TT GEN 02 — the cloud stage, reproducibly

An SDK Demo Library entry, in the library's form: a claim in segment form.
An initial state, a final state, and the receipted crossings between them.
The replay is the verification; the claim is exactly as large as the segment
reaches, and no larger.

## What GEN 02 is

The cured generation of `SELF_BUILD_CLOUD_FROM_TT` (GEN 01, preserved as
filed in `examples/self_build_cloud_from_tt/`). The claim, all seven
tables, the faced proof chain, and the combined-crossing trajectory are
GEN 01's, unchanged. The defect cured here is the one GEN 02 of the node,
app, browser, and OS entries cured there: this package bundles the GEN
01-lineage node generator, which minted the node's genesis identity from
`os.urandom`. A random root cascades through every later hash, so GEN 01's
combined birth could never be re-run to the same bytes, and GEN 01's replay
could not see it — it verified the packaged chains replay and conform,
which a random identity passes.

GEN 02 derives the bundled node's identity instead of minting it:

```
identity_binding = sha256(table_digest | birth act)
```

— the production StegNode derivation (StegVerse-Labs/StegNode). Measured
at the cure: the regenerated **app chain, browser chain, OS chain, network
chain, VM chain, and cloud chain are all byte-identical to GEN 01's filed
chains** (app head `23ec2b4e…`, browser head `658865b9…`, OS head
`54fd2c2e…`, network head `52d9d92f…`, VM head `bcf0821a…`, cloud head
`e432cd32…`) — none of those levels carried the defect — and the
regenerated node chain differs from GEN 01's only through the cured
genesis identity and its cascade, same 8 entries, same trajectory.
`replay_segment.py` is extended with the gates GEN 01 lacked: the combined
birth is re-run from the packaged generators and all seven produced chains
must equal the packaged crossings chains **byte for byte**. (A second,
mechanical fix rides along: GEN 01's driver copied the chains into
`crossings/` without creating the directory, which worked only inside the
shipped package; GEN 02's driver creates its output directory, so the
birth re-runs from a bare copy of the package files.)

## The claim

A StegCloud is generated from the CLOUD transition table alone
(`generate_cloud.py` + `cloud_table_gen01.json`), the way each level below
it is generated from its own table: the StegVM, StegNetwork, StegOS,
StegBrowser, StegApp, and the StegNode — the node generated from the GEN
05 table, the first stage run under the declaration layer (exit
declarations and terminal bindings) that GEN 05 added to the language.
The seven levels are derived separately and born together at the time of
one crossing. Mid-life, a member of the pool is lost: the loss is
localized on the named member, work downstream reads SHADOWED, the pool
re-derives CURRENT from the member records, and its standing is derived
from the placement records.

A cloud is not a place and not a residence. It is capacity born by
placement: summoned by an act that needs capacity beyond one machine,
dissolved when the act completes, holding nothing between acts. Its
capacity picture is a derivation at query time from the records of the
machines it pools.

## The segment

- **Initial state.** No cloud. The CLOUD table GEN 01 stands (digest in
  `segment.json`); the node table is the GEN 05 table, under the
  declaration layer; the faced record is the SV-011 proof chain
  (`faced_proof_chain.jsonl`, a head-verified copy of SV-011/crossing).
- **The crossing.** Seven chains in `crossings/`, one crossing_id on all
  of them; the cloud's summon cites the faced proof head; mid-life a
  member loss is localized on member vm-2, downstream reads SHADOWED, and
  the pool re-derives CURRENT from the member records.
- **Final state.** All seven released. Between crossings, nothing is
  resident at any level.

The faced proof chain was read, never written.

## Verify it

```
python3 replay_segment.py
```

Standard library only, no network. The script replays the faced proof
chain and all seven packaged chains, checks every entry against its
table's rows, checks the cloud's binding to the faced head and the shared
crossing_id, checks the DEGRADED-and-re-derived passage of the cloud
trajectory, then re-runs the combined birth from the packaged generators
in a temporary directory and requires all seven regenerated chains to be
byte-identical to the packaged ones. It prints `CLOUD STAGE REPLAY: MATCH`
only if all of it holds. (`combined_crossing.py` re-runs the birth in
place.)

## Bounds

Cloud stage only; DNS is its own experiment and inherits nothing from
this segment — including this cure: the package above this stage bundles
a node generator of the same lineage and carries the same mint until its
own GEN 02 generation. The CLOUD table is the first stage table born
with the GEN 05 declaration layer (exit declarations and terminal
bindings). The cloud faced a packaged copy of the proof chain
(head-verified); the live repo is SV-011/crossing. Generator authorship
bound stands as in SELF_BUILD_FROM_TT: authored by a seat that has read
the reference implementation; a blind-generator re-run remains the
stronger test and stays open.
