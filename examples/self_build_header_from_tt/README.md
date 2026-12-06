# HEADER PROOF GEN 01 — the affiliation header, proven the way the stages are proven

An SDK Demo Library entry, in the library's form: a claim in segment form.
An initial state, a final state, and the receipted crossings between them.
The replay is the verification; the claim is exactly as large as the segment
reaches, and no larger.

This package discharges the **header-affiliation-display** line of the
capability census (QUEUE__WORK__COMPANY__KV__CAPABILITY__PROOFS__01,
GEN 08): the header receives the same treatment as the capabilities
below it — its governing elements stated as a table, its operation
generated from the table alone, its displays replay-verifiable against
the records they derive from. It builds directly on the membership
proof: the header is that proof's derivation, surfaced.

## The claim

The header is a **derivation surface holding no state of its own**.
Faced with the records of five KVs, its dropdown offers **exactly the
KVs where the holder's standing is in force** — class from each KV's
genesis, role from its governing grant, or ownership by nature of the
holder's own KV. Its exclusions are derived and named: a KV the holder
only knocked at, and one whose grant was revoked, produce **no row**.
The **role in force** is the selected KV's role, re-derived at every
render; selecting is a view act that **writes to nothing**. A
superseding grant on a faced record changes the next render with no
header-side update, and a second holder over the same records derives
a different header.

## The governing elements (`header_table_gen01.json`)

Seven rows across four aspects — ROW_DERIVATION, ROW_CONTENT,
ROLE_IN_FORCE, NO_STATE — each row digest-pinned, the table digest
`sha256:5199df1f…` computed over the row digests in the stage pattern.
`python3 check_table.py` prints `TABLE CONFORMANT`.

## The segment

- **Initial state.** No instance. The governing record is the header
  table; the faced records are five fixture KV chains: BobKV (personal,
  the holder's own), FamilyKV (Bob granted co_owner), CompanyKV (Bob
  granted employee), StrangerKV (Bob knocked only; Eve granted member),
  RevokedKV (Bob granted, then revoked).
- **The crossing.** Four renders from one generated instance: Bob
  selecting FamilyKV, CompanyKV, then BobKV — his rows identical each
  time, the role in force following the selection (co_owner, employee,
  owner) — and Eve selecting StrangerKV over the same records, deriving
  a different, smaller header. The faced files' digests before and
  after are equal: the renders wrote nothing.
- **Final state.** Nothing resident and nothing changed. The header
  holds no state; that is the claim.

## The bounds

Fixture grade. The faced records are small standing records built for
this proof; the renders are derivations over fixture chains, not the
live StegWS header over running KVs — the native build (Build 32 in the
app sources) is built but was not proven, and this segment is the proof
form, not a migration of the app. Pixel placement (the role
right-aligned) is presentation, asserted by the design of record, not
exercised here.

## Verify

```
python3 check_table.py     # TABLE CONFORMANT
python3 run_battery.py     # regenerates the segment
python3 replay_segment.py  # HEADER REPLAY: MATCH (10/10)
```

Standard library only, no network.
