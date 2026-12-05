# SELF_BUILD_BROWSER_FROM_TT — the browser stage: three levels, one birth

An SDK Demo Library entry, in the library's form: a claim in segment form.
An initial state, a final state, and the receipted crossings between them.
The replay is the verification.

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
python3 combined_crossing.py   # regenerates the combined birth
python3 replay_segment.py      # verifies the packaged segment
```

Standard library only, no network. Prints `BROWSER STAGE REPLAY: MATCH`
only if every check holds.

## Bounds

Browser stage only. The OS, network, VM, cloud, and DNS stages are their
own experiments; none inherits this segment's standing. Generator
authorship bound as in SELF_BUILD_FROM_TT.
