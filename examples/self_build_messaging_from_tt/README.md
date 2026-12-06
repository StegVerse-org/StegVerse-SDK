# MESSAGING ACTS PROOF GEN 01 — DMs as receipted acts, proven the way the stages are proven

An SDK Demo Library entry, in the library's form: a claim in segment form.
An initial state, a final state, and the receipted crossings between them.
The replay is the verification; the claim is exactly as large as the segment
reaches, and no larger.

This package discharges the **messaging-dms** line of the capability census
(QUEUE__WORK__COMPANY__KV__CAPABILITY__PROOFS__01, GEN 08): messaging
receives the same treatment as the capabilities below it — its governing
elements stated as a table, its operation generated from the table alone,
its acts replay-verifiable against the chain they stand on.

## The claim

Direct messages are **receipted acts on the KV's own chain**: a SEND entry
carrying the body digest, paired immediately with its **DELIVERY** entry
citing the SEND hash. **Reading is a derivation, not an act** — the inbox
is derived at query time by replaying the chain, and no READ entry ever
exists. Only **members** send or receive; membership itself is derived
from the chain's MEMBER_GRANT entries, and a non-member's send or address
is refused under `NOT_A_MEMBER`, leaving no entry. Bodies are KV content
held **off the chain**, addressed by digest; a tampered body is caught at
derivation.

## The governing elements (`messaging_table_gen01.json`)

Seven rows across four aspects — ACT_FORM, READ_DERIVATION,
MEMBERSHIP_GATE, CONTENT_BINDING — each row digest-pinned, the table
digest `sha256:d3e14a9a…` computed over the row digests in the stage
pattern. `python3 check_table.py` prints `TABLE CONFORMANT`.

## The segment

- **Initial state.** No instance. The governing record is the messaging
  table; the faced record is a fixture KV chain (3 entries: the KV
  genesis and two MEMBER_GRANT entries — Alice, co-owner; Bob, member).
- **The crossing.** One battery of five send attempts from one generated
  instance: three member sends (each appending its SEND + DELIVERY pair)
  and two refusals (Mallory as sender, Mallory as recipient — both
  `NOT_A_MEMBER`, neither appending anything). Three message bodies land
  in the content store, each addressed by the digest its SEND carries.
- **Final state.** The chain stands at 9 entries, head `f01fad42…`. The
  derived views stand beside it: Bob's inbox holds two messages in chain
  order, Alice's one, each view citing the chain head it derived from.

## The bounds

Fixture grade. The fixture KV is a small standing record built for this
proof; the battery's acts are scripted fixture acts, not live traffic
between running KVs. Cross-KV delivery — a send whose recipient stands
on another KV's chain, reached by an InTr hop — is a composition above
this segment and is not claimed here.

## Verify

```
python3 check_table.py     # TABLE CONFORMANT
python3 run_battery.py     # regenerates the segment
python3 replay_segment.py  # MESSAGING ACTS REPLAY: MATCH (10/10)
```

Standard library only, no network.
