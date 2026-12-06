# MEMBERSHIP PROOF GEN 01 — affiliation, proven the way the stages are proven

An SDK Demo Library entry, in the library's form: a claim in segment form.
An initial state, a final state, and the receipted crossings between them.
The replay is the verification; the claim is exactly as large as the segment
reaches, and no larger.

This package discharges the **membership-affiliation** line of the
capability census (QUEUE__WORK__COMPANY__KV__CAPABILITY__PROOFS__01,
GEN 08): membership receives the same treatment as the capabilities
below it — its governing elements stated as a table, its operation
generated from the table alone, its standings replay-verifiable against
the org's own record.

## The claim

Affiliation begins with a **knock** — an input act any party may make,
received unconditionally, changing no standing. **Admission** is the org
owner's governed determination after input, answering the knock by hash:
it issues as a **MEMBER_GRANT** on the org's own chain, the only form
membership takes, or stands as an **ADMISSION_REFUSAL** of record. The
**role belongs to the relationship** and is named in the grant; a later
grant **supersedes** the role, a **revoke** ends the membership, and
standing — member or not, in what role — is **derived at query time**
from the org's own record, never stored.

## The governing elements (`membership_table_gen01.json`)

Eight rows across four aspects — KNOCK, ADMISSION, GRANT,
STANDING_DERIVATION — each row digest-pinned, the table digest
`sha256:90ca759d…` computed over the row digests in the stage pattern.
`python3 check_table.py` prints `TABLE CONFORMANT`.

## The segment

- **Initial state.** No instance. The governing record is the membership
  table; the faced record is a fixture org chain (1 entry: the org
  genesis, naming FixtureOrgKV and its owner, Alice).
- **The crossing.** One battery of eleven acts from one generated
  instance: Bob knocks, is granted member, then co_owner (the later
  grant supersedes); Carol knocks and is declined — a refusal of record,
  not silence; Dave knocks and is never determined, standing KNOCKED;
  Eve knocks, is granted, and is revoked. Two gated attempts (admission
  with no knock, admission by a non-owner) are refused and append
  nothing.
- **Final state.** The chain stands at 10 entries, head `f02ecf7c…`.
  The derived roster stands beside it: Bob MEMBER as co_owner, Carol
  REFUSED, Dave KNOCKED, Eve REVOKED.

## The bounds

Fixture grade. The fixture org is a small standing record built for
this proof; the battery's acts are scripted fixture acts, not live
admissions on a running org KV. The header affiliation display and the
family co-owner application are separate census lines above this one
and are not claimed here.

## Verify

```
python3 check_table.py     # TABLE CONFORMANT
python3 run_battery.py     # regenerates the segment
python3 replay_segment.py  # MEMBERSHIP REPLAY: MATCH (11/11)
```

Standard library only, no network.
