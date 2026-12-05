# SELF_BUILD_NETWORK_FROM_TT — the network stage: five levels, one birth

An SDK Demo Library entry, in the library's form: a claim in segment form.
An initial state, a final state, and the receipted crossings between them.
The replay is the verification.

## The claim

A StegNetwork is generated from the NETWORK transition table alone. The
network is the one intended dependency — the thing that connects the
nodes — and it is still not a residence: a path is born for a crossing
and dies at its receipt. Path state is a derivation at query time,
including degradation: a loss is localized on a named segment
(StegNeuro), work downstream of it reads SHADOWED, and the shadow lifts
only for work after the segment replays clean. Transit is a governed
crossing. And the network stands only as the records of what it carried
stand.

In this segment the network is combined with the four levels below it —
StegNode GEN 04, StegApp APP GEN 01, StegBrowser BROWSER GEN 01, StegOS
OS GEN 01 — and the five are born together at the time of one crossing.
Inside the single act: the network links bound to the SV-011 proof
chain; the OS boots; the app derives the Entity's face; the browser
presents the app's record; a loss is localized on the segment between
link and OS and the path is re-derived CURRENT before anything transits;
the node crosses, the OS dispatches, the network transits; five
standings are reached by five replays; and all five release, the network
unlinking last.

## The segment

- **Initial state.** No network. The NETWORK table GEN 01 stands (digest
  in `segment.json`); the faced record is the SV-011 proof chain
  (`faced_proof_chain.jsonl`, a head-verified copy of SV-011/crossing).
- **The crossing.** Five chains in `crossings/`, one crossing_id on all
  of them; the network chain passes through DEGRADED and back to
  CURRENT, both transitions on its own rows.
- **Final state.** All five released. Between crossings, nothing is
  resident at any level.

The faced proof chain was read, never written.

## Verify it

```
python3 combined_crossing.py   # regenerates the combined birth
python3 replay_segment.py      # verifies the packaged segment
```

Standard library only, no network. Prints `NETWORK STAGE REPLAY: MATCH`
only if every check holds.

## Bounds

Network stage only. The VM, cloud, and DNS stages are their own
experiments; none inherits this segment's standing. Generator authorship
bound as in SELF_BUILD_FROM_TT.
