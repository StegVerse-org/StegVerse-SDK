# SELF_BUILD_VM_FROM_TT — the VM stage: six levels, one birth, one replacement

An SDK Demo Library entry, in the library's form: a claim in segment form.
An initial state, a final state, and the receipted crossings between them.
The replay is the verification.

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
python3 combined_crossing.py   # regenerates the combined birth
python3 replay_segment.py      # verifies the packaged segment
```

Standard library only, no network. Prints `VM STAGE REPLAY: MATCH` only
if every check holds.

## Bounds

VM stage only. The cloud and DNS stages are their own experiments; none
inherits this segment's standing. Generator authorship bound as in
SELF_BUILD_FROM_TT.
