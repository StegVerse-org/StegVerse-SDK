# SELF_BUILD_VM_FROM_TT GEN 02 — the VM stage, reproducibly

An SDK Demo Library entry, in the library's form: a claim in segment form.
An initial state, a final state, and the receipted crossings between them.
The replay is the verification; the claim is exactly as large as the segment
reaches, and no larger.

## What GEN 02 is

The cured generation of `SELF_BUILD_VM_FROM_TT` (GEN 01, preserved as
filed in `examples/self_build_vm_from_tt/`). The claim, all six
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
at the cure: the regenerated **app chain, browser chain, OS chain,
network chain, and VM chain are all byte-identical to GEN 01's filed
chains** (app head `d6dbcfa0…`, browser head `72f9268f…`, OS head
`35ff47bd…`, network head `23c061b4…`, VM head `a4d558e5…`) — none of
those levels carried the defect — and the regenerated node chain differs
from GEN 01's only through the cured genesis identity and its cascade,
same 8 entries, same trajectory. `replay_segment.py` is extended with
the gates GEN 01 lacked: the combined birth is re-run from the packaged
generators and all six produced chains must equal the packaged crossings
chains **byte for byte**. (A second, mechanical fix rides along: GEN 01's
driver copied the chains into `crossings/` without creating the
directory, which worked only inside the shipped package; GEN 02's driver
creates its output directory, so the birth re-runs from a bare copy of
the package files.)

## The claim

A StegVM is generated from the VM transition table alone. A VM is an
ephemeral instance that exists when called: provisioned by the act that
needs a machine, born from a restore record it is bound to at provision,
and gone between acts. Replacement is a first-class transition, not a
disaster: it is detected by relative change, work downstream of it reads
SHADOWED until re-derivation, and the reborn machine stands as the same
logical VM because the record, not the machine, is the continuity.
Standing is by replay of the hosted records, and it survives replacement
for the same reason.

In this segment the VM is combined with the five levels below it —
StegNode GEN 04, StegApp APP GEN 01, StegBrowser BROWSER GEN 01, StegOS
OS GEN 01, StegNetwork NETWORK GEN 01 — and the six are born together at
the time of one crossing. Six standings are reached by six replays. Then
the VM is replaced: the change is detected, the machine is released and
reborn from its restore record, its state is re-derived CURRENT, and the
standing taken before the replacement still stands after it.

This is not a metaphor for the fleet that hosts the ecosystem; it is the
same grammar the fleet already lives under, stated as a table and proven
as a segment.

## The segment

- **Initial state.** No VM. The VM table GEN 01 stands (digest in
  `segment.json`); the faced record is the SV-011 proof chain
  (`faced_proof_chain.jsonl`, a head-verified copy of SV-011/crossing).
- **The crossing.** Six chains in `crossings/`, one crossing_id on all
  of them; the VM chain passes through REPLACED and back to CURRENT, and
  carries two provisions — the birth and the rebirth — both on its rows.
- **Final state.** All six released. Between crossings, nothing is
  resident at any level.

The faced proof chain was read, never written.

## Verify it

```
python3 replay_segment.py
```

Standard library only, no network. The script replays the faced proof
chain and all six packaged chains, checks every entry against its
table's rows, checks the VM provision's binding to the faced head and
the shared crossing_id, checks the replacement trajectory — REPLACED,
reborn, re-derived CURRENT, standing intact — then re-runs the combined
birth from the packaged generators in a temporary directory and requires
all six regenerated chains to be byte-identical to the packaged ones. It
prints `VM STAGE REPLAY: MATCH` only if all of it holds.
(`combined_crossing.py` re-runs the birth in place; `verify_stage.py`
is the same verifier as `replay_segment.py`, as in GEN 01.)

## Bounds

VM stage only; the cloud and DNS stages are their own experiments and
inherit nothing from this segment — including this cure: the packages
above this stage bundle node generators of the same lineage and carry
the same mint until their own GEN 02 generations. The VM faced a
packaged copy of the proof chain (head-verified); the live repo is
SV-011/crossing. Generator authorship bound stands as in
SELF_BUILD_FROM_TT: authored by a seat that has read the reference
implementation; a blind-generator re-run remains the stronger test and
stays open.
