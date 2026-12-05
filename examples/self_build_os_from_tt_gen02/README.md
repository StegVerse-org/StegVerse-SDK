# SELF_BUILD_OS_FROM_TT GEN 02 — the OS stage, reproducibly

An SDK Demo Library entry, in the library's form: a claim in segment form.
An initial state, a final state, and the receipted crossings between them.
The replay is the verification; the claim is exactly as large as the segment
reaches, and no larger.

## What GEN 02 is

The cured generation of `SELF_BUILD_OS_FROM_TT` (GEN 01, preserved as
filed in `examples/self_build_os_from_tt/`). The claim, all four
tables, the faced proof chain, and the combined-crossing trajectory are
GEN 01's, unchanged. The defect cured here is the one GEN 02 of the node,
app, and browser entries cured there: this package bundles the GEN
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
at the cure: the regenerated **app chain, browser chain, and OS chain are
all byte-identical to GEN 01's filed chains** (app head `5da2037e…`,
browser head `f189cc57…`, OS head `b9398808…`) — none of those levels
carried the defect — and the regenerated node chain differs from GEN 01's
only through the cured genesis identity and its cascade, same 8 entries,
same trajectory. `replay_segment.py` is extended with the gates GEN 01
lacked: the combined birth is re-run from the packaged generators and all
four produced chains must equal the packaged crossings chains **byte for
byte**. (A second, mechanical fix rides along: GEN 01's driver copied the
chains into `crossings/` without creating the directory, which worked only
inside the shipped package; GEN 02's driver creates its output directory,
so the birth re-runs from a bare copy of the package files.)

## The claim

A StegOS is generated from the OS transition table alone: a host for acts,
not a residence. It is booted by an act that needs a host and shuts down
when the act completes — no process outlives its act, and what persists is
the record, never the OS. Its process table is a derivation from its chain
at query time. Dispatch of a hosted act is a governed crossing. And it
stands only as the records of the acts it hosted stand.

In this segment the OS is combined with the three levels below it — a
StegNode from GEN 04, a StegApp from APP GEN 01, a StegBrowser from
BROWSER GEN 01 — and the four are born together at the time of one
crossing. Inside the single act: the OS boots bound to the SV-011 proof
chain; the app derives the Entity's face from that chain; the browser
presents the app's record; the node crosses; the OS dispatches the
crossing; four standings are reached by four replays (the node's by its
own chain, the app's by the faced proof chain, the browser's by the
record it presented, the OS's by the hosted node record); and all four
release, the OS shutting down last.

## The segment

- **Initial state.** No OS. The OS table GEN 01 stands (digest in
  `segment.json`); the faced record is the SV-011 proof chain
  (`faced_proof_chain.jsonl`, a head-verified copy of SV-011/crossing).
- **The crossing.** Four chains in `crossings/`, one crossing_id on all
  of them; the OS's boot cites the faced proof head, and the browser's
  opening cites an app-chain head that stands in the final app chain.
- **Final state.** All four released. Between crossings, nothing is
  resident at any level.

The faced proof chain was read, never written.

## Verify it

```
python3 replay_segment.py
```

Standard library only, no network. The script replays the faced proof
chain and all four packaged chains, checks every entry against its
table's rows, checks the app's binding to the faced head, the browser's
binding to an app-chain head, the OS boot's binding to the faced head,
and the shared crossing_id, then re-runs the combined birth from the
packaged generators in a temporary directory and requires all four
regenerated chains to be byte-identical to the packaged ones. It prints
`OS STAGE REPLAY: MATCH` only if all of it holds.
(`combined_crossing.py` re-runs the birth in place; `verify_stage.py`
is the same verifier as `replay_segment.py`, as in GEN 01.)

## Bounds

OS stage only; the network, VM, cloud, and DNS stages are their own
experiments and inherit nothing from this segment — including this
cure: the packages above this stage bundle node generators of the same
lineage and carry the same mint until their own GEN 02 generations. The
OS faced a packaged copy of the proof chain (head-verified); the live
repo is SV-011/crossing. Generator authorship bound stands as in
SELF_BUILD_FROM_TT: authored by a seat that has read the reference
implementation; a blind-generator re-run remains the stronger test and
stays open.
