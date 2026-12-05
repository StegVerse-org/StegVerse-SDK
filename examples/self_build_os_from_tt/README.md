# SELF_BUILD_OS_FROM_TT — the OS stage: four levels, one birth

An SDK Demo Library entry, in the library's form: a claim in segment form.
An initial state, a final state, and the receipted crossings between them.
The replay is the verification.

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
  of them.
- **Final state.** All four released. Between crossings, nothing is
  resident at any level.

The faced proof chain was read, never written.

## Verify it

```
python3 combined_crossing.py   # regenerates the combined birth
python3 replay_segment.py      # verifies the packaged segment
```

Standard library only, no network. Prints `OS STAGE REPLAY: MATCH` only
if every check holds.

## Bounds

OS stage only. The network, VM, cloud, and DNS stages are their own
experiments; none inherits this segment's standing. Generator authorship
bound as in SELF_BUILD_FROM_TT.
