# SELF_BUILD_APP_FROM_TT GEN 02 — the app stage, reproducibly

An SDK Demo Library entry, in the library's form: a claim in segment form.
An initial state, a final state, and the receipted crossings between them.
The replay is the verification; the claim is exactly as large as the segment
reaches, and no larger.

## What GEN 02 is

The cured generation of `SELF_BUILD_APP_FROM_TT` (GEN 01, preserved as filed
in `examples/self_build_app_from_tt/`). The claim, both tables, the faced
proof chain, and the combined-crossing trajectory are GEN 01's, unchanged.
The defect cured here is the one GEN 02 of the node entry cured there: this
package bundles the GEN 01-lineage node generator, which minted the node's
genesis identity from `os.urandom`. A random root cascades through every
later hash, so GEN 01's combined birth could never be re-run to the same
bytes, and GEN 01's replay could not see it — it verified the packaged
chains replay and conform, which a random identity passes.

GEN 02 derives the bundled node's identity instead of minting it:

```
identity_binding = sha256(table_digest | birth act)
```

— the production StegNode derivation (StegVerse-Labs/StegNode). Measured at
the cure: the regenerated **app chain is byte-identical to GEN 01's filed
app chain** (head `92324b62…`) — the app level never carried the defect —
and the regenerated node chain differs from GEN 01's only through the cured
genesis identity and its cascade, same 8 entries, same trajectory.
`replay_segment.py` is extended with the gates GEN 01 lacked: the combined
birth is re-run from the packaged generators and both produced chains must
equal the packaged crossings chains **byte for byte**. (A second, mechanical
fix rides along: GEN 01's driver copied the chains into `crossings/` without
creating the directory, which worked only inside the shipped package; GEN
02's driver creates its output directory, so the birth re-runs from a bare
copy of the package files.)

## The claim

The app stage of the generation discipline: a StegApp generated from the
APP transition table alone, facing the SV-011 proof chain (SV-011/crossing)
read-only; node and app derived separately, combined, and born together at
the time of one crossing — the app deriving the Entity's face from the
proof chain inside the same act in which the node crosses — and both
released at its receipt.

## The segment

- **Initial state.** No app. The governing records are the APP GEN 01 table
  and the node GEN 04 table; the faced record is the SV-011 proof chain
  (6 entries, head `c65b4715…`, packaged read-only as
  `faced_proof_chain.jsonl`).
- **The combined crossing.** The app is invoked bound to the faced chain,
  citing its head; it derives the Entity's face from the proof chain
  (the founding segment, replay MATCH); one crossing_id links both chains
  as the app submits and the node crosses; both reach STANDING by replay;
  both release. The faced proof chain was read, never written.
- **Final state.** Nothing resident at either level; the derivations and
  the chains stand.

## Verify it

```
python3 replay_segment.py
```

Standard library only, no network. The script replays the faced proof
chain and both packaged chains, checks every entry against its table's
rows, checks the app's binding to the faced head and the shared
crossing_id, then re-runs the combined birth from the packaged generators
in a temporary directory and requires both regenerated chains to be
byte-identical to the packaged ones. It prints `APP STAGE REPLAY: MATCH`
only if all of it holds. (`combined_crossing.py` re-runs the birth in
place; `verify_stage.py` is the same verifier as `replay_segment.py`, as
in GEN 01.)

## Bounds

App stage only; the browser, OS, network, VM, cloud, and DNS stages are
their own experiments and inherit nothing from this segment — including
this cure: the packages above this stage bundle node generators of the
same lineage and carry the same mint until their own GEN 02 generations.
The app faced a packaged copy of the proof chain (head-verified at
invocation); the live repo is SV-011/crossing. Generator authorship bound
stands as in SELF_BUILD_FROM_TT: authored by a seat that has read the
reference implementation; a blind-generator re-run remains the stronger
test and stays open.
