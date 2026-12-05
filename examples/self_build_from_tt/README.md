# SELF_BUILD_FROM_TT — a node generated from the transition table

An SDK Demo Library entry, in the library's form: a claim in segment form.
An initial state, a final state, and the receipted crossings between them.
The replay is the verification; the claim is exactly as large as the segment
reaches, and no larger.

## The claim

A StegNode can be generated from the transition table alone — the table
carried as data inside the node, every act executed by looking up its row,
an act with no row refused. Where the table cannot carry the trajectory, the
failure names a gap in the language, and the language extends by a new
generation. Nothing here was written to resemble the table; it is generated
from it.

## The segment

- **Initial state.** No node. The governing record is the GEN 03 transition
  table (five aspects, eleven rows; digest in `segment.json`).
- **Crossing 1 (run 02).** A node generated from GEN 03 ran its cycle:
  genesis, ingress, a crossing the door denied — and then the trajectory
  stopped. GEN 03 declares HELD a terminal with no exit row, so the held
  crossing could never be re-presented. The trajectory ended at
  CROSSING = HELD. Gap named: G-3.
- **The language extends.** GEN 04 adds the two HELD exits — re-presentation
  admitted, or withdrawal by the assertor — with every GEN 03 row unchanged.
- **Crossing 2 (run 03).** The node regenerated from GEN 04 ran the same
  cycle, and the held crossing completed: HELD → OUTSIDE. The node reached
  STANDING, by replay of its own chain, and released.
- **Final state.** GEN 04 stands as the governing record; the node's final
  aspect tuple is recorded in `segment.json`.

## Verify it

```
python3 replay_segment.py
```

Standard library only, no network. The script rebuilds both nodes from the
packaged tables in a temporary directory, re-runs both cycles (including the
refusals), replays the two filed run chains in `crossings/`, and checks
every chain entry against its table's rows. It prints
`SEGMENT REPLAY: MATCH` only if all of it holds.

## Bounds

First-blocks scope: this segment covers StegNode. The generator was authored
by a seat that has read the reference implementation; it operates only on
the table, and a blind-generator re-run remains the stronger test and stays
open. Each level of capability above the node — app, browser, OS, network,
VM, cloud, DNS — is generated from its governing elements as its own
experiment; no level inherits this segment's standing.

The runs were filed as positions on Sandbox matter
SELF-BUILD-FROM-RENDERING-001, with run records in the Ecosystem KV
coordination folder.
