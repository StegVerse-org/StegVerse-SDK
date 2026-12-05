# SELF_BUILD_BROWSER_FROM_TT GEN 02 — the browser stage, reproducibly

An SDK Demo Library entry, in the library's form: a claim in segment form.
An initial state, a final state, and the receipted crossings between them.
The replay is the verification; the claim is exactly as large as the segment
reaches, and no larger.

## What GEN 02 is

The cured generation of `SELF_BUILD_BROWSER_FROM_TT` (GEN 01, preserved as
filed in `examples/self_build_browser_from_tt/`). The claim, all three
tables, the faced proof chain, and the combined-crossing trajectory are
GEN 01's, unchanged. The defect cured here is the one GEN 02 of the node
and app entries cured there: this package bundles the GEN 01-lineage node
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
at the cure: the regenerated **app chain and browser chain are both
byte-identical to GEN 01's filed chains** (app head `18f58763…`, browser
head `56bf840d…`) — neither level carried the defect — and the regenerated
node chain differs from GEN 01's only through the cured genesis identity
and its cascade, same 8 entries, same trajectory. `replay_segment.py` is
extended with the gates GEN 01 lacked: the combined birth is re-run from
the packaged generators and all three produced chains must equal the
packaged crossings chains **byte for byte**. (A second, mechanical fix
rides along: GEN 01's driver copied the chains into `crossings/` without
creating the directory, which worked only inside the shipped package;
GEN 02's driver creates its output directory, so the birth re-runs from
a bare copy of the package files.)

## The claim

A StegBrowser is generated from the BROWSER transition table alone: a
presenter, not a holder. Born when an act opens it; its tabs are state that
survives closing because the tab record persists while the browser does
not; a navigation is asked unconditionally and admitted or held at the
governed door; and it stands only as what it presents stands.

In this segment the browser is combined with the two levels below it — a
StegNode from GEN 04, a StegApp from APP GEN 01 — and the three are born
together at the time of one crossing. Inside the single act: the app is
invoked bound to the SV-011 proof chain and derives the Entity's face from
it; the browser opens with a tab facing the app's chain and presents what
the app's record replays; the app submits; the node crosses; the browser
navigates; three standings are reached by three replays (the node's by its
own chain, the app's by the faced proof chain, the browser's by the record
it presented); and all three release.

## The segment

- **Initial state.** No browser. The BROWSER table GEN 01 stands (digest
  in `segment.json`); the faced record is the SV-011 proof chain
  (`faced_proof_chain.jsonl`, a head-verified copy of SV-011/crossing).
- **The crossing.** Three chains in `crossings/`, one crossing_id on all
  of them; the browser's opening cites an app-chain head that stands in
  the final app chain.
- **Final state.** All three released. Between crossings, nothing is
  resident at any level.

The faced proof chain was read, never written.

## Verify it

```
python3 replay_segment.py
```

Standard library only, no network. The script replays the faced proof
chain and all three packaged chains, checks every entry against its
table's rows, checks the app's binding to the faced head, the browser's
binding to an app-chain head, and the shared crossing_id, then re-runs
the combined birth from the packaged generators in a temporary directory
and requires all three regenerated chains to be byte-identical to the
packaged ones. It prints `BROWSER STAGE REPLAY: MATCH` only if all of it
holds. (`combined_crossing.py` re-runs the birth in place; `verify_stage.py`
is the same verifier as `replay_segment.py`, as in GEN 01.)

## Bounds

Browser stage only; the OS, network, VM, cloud, and DNS stages are their
own experiments and inherit nothing from this segment — including this
cure: the packages above this stage bundle node generators of the same
lineage and carry the same mint until their own GEN 02 generations. The
browser faced a packaged copy of the proof chain (head-verified); the
live repo is SV-011/crossing. Generator authorship bound stands as in
SELF_BUILD_FROM_TT: authored by a seat that has read the reference
implementation; a blind-generator re-run remains the stronger test and
stays open.
