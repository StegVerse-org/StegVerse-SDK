# SELF_BUILD_APP_FROM_TT — the app stage, born together with the node at a crossing

An SDK Demo Library entry, in the library's form: a claim in segment form.
An initial state, a final state, and the receipted crossings between them.
The replay is the verification.

## The claim

Levels do not accumulate into a standing composite. Each level is derived
from its governing elements; the derivations are combined; and the combined
whole is born together at the time of a crossing, lives for that crossing,
and dies at its receipt.

This segment performs the app stage under that law. A StegApp is generated
from the APP transition table alone (13 rows, five aspects: a face, not a
holder — born by invocation, deriving what it shows from the record it
faces, holding no state, crossing only through governed hops, standing
only as the faced record stands). A StegNode is generated from its GEN 04
table. The two are combined in one crossing: inside a single act, the app
is invoked bound to the SV-011 proof chain, derives the Entity's face from
it (the founding segment, replay MATCH), submits, the node crosses, both
reach standing by replay, and both release.

## The segment

- **Initial state.** No app. The APP table GEN 01 stands (digest in
  `segment.json`); the faced record is the SV-011 proof chain for crossing
  (`faced_proof_chain.jsonl`, a head-verified copy of SV-011/crossing).
- **The crossing.** `crossings/node_chain.jsonl` and
  `crossings/app_chain.jsonl`: one crossing_id on both chains; the app's
  invocation entry cites the faced chain's head; the app's standing was
  reached by the faced record's replay, not its own.
- **Final state.** Both released. Between crossings nothing is resident at
  either level; the derivations and the chains stand.

The faced proof chain was read, never written. This demonstration's
crossing receipts live on the two chains in this package, not on the
Entity's proof chain.

## Verify it

```
python3 combined_crossing.py   # regenerates the combined birth
python3 replay_segment.py      # verifies the packaged segment
```

Standard library only, no network. Prints `APP STAGE REPLAY: MATCH` only
if every check holds.

## Bounds

App stage only. The browser, OS, network, VM, cloud, and DNS stages are
their own experiments; none inherits this segment's standing. Generator
authorship bound as in SELF_BUILD_FROM_TT.
