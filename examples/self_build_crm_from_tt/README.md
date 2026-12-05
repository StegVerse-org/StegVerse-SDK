# CRM CAPABILITY PROOF — GEN 01

ProjectID: COMPANY-KV-CRM-001
FUNDED: StegVerse ecosystem build (internal fixture proof; no external or customer funds)

The stage proof for **W-1, the CRM capability**, under
`QUEUE__WORK__COMPANY__KV__CAPABILITY__PROOFS__01` — the first
product capability on the capability ladder. Its market evidence is
the demand specimen (`DEMAND_SIGNAL__SPECIMEN__01`, 2026-12-05): a
public ask for leads, customers and follow-ups; a sales pipeline and
marketing automation; agent management and performance tracking;
commission tracking and payouts — across multiple business units.
This package is built to that ask, line for line.

Built in the ladder's manner, with suite discipline inside it:
governing elements as a digest-pinned record, a generator, a segment,
a replay, a manifest, and a self-check. Standard library only.

## The claim being proven

A CompanyKV's CRM is **generated from the owner's intake answers** —
the intake is its governing table — never hand-configured. Business
units, pipeline stages, agent roster, commission rules, follow-up
cadence, and automation rules all derive from the intake record. Its
operation is dynamic: the **Assistant performs the acts** on the KV's
chain, **EOS answers from the CRM's own chain**, and performance and
follow-ups are **derivations at query time**. The CRM's state at any
moment stands only while its chain replays.

## The construction

- **Intake as table.** `intake_gen01.json` is the fixture owner's
  answers: three business units, each with its own commission rule
  (rate + agent split, in basis points as data); a six-stage pipeline
  with an exit stage and a transition policy (advance to the next
  stage only; exit from any open stage); a follow-up cadence per open
  stage; a four-agent roster with unit assignments; two automation
  rules; payout terms. Pinned by `intake_digest`.
- **Generator.** `generate_crm.py` derives the CRM from the intake
  alone: the explicit admissible-transition table, the commission
  rule per unit (house share derived as the complement), the cadence,
  the roster. Nothing about the fixture company is hardcoded in it —
  change the intake, get a different CRM. The generated CRM is
  canonical and digest-pinned (`generated/crm.json`).
- **The segment.** A fixture CompanyKV chain in the ecosystem hash
  grammar. The generation is receipted against the intake; five leads
  are created across the three units; the pipeline advances under the
  generated table; one out-of-table transition (`contacted → won`) is
  attempted and **refused**, receipted with the predicate
  `TRANSITION_NOT_ADMISSIBLE`, the lead unmoved; a sale closes at
  $2,500.00 and its **commission crossing** is computed from the
  intake rule and receipted, the agent payout standing as the
  crossing's destination action; an **EOS-style answer** about the
  pipeline is recorded with citations into the chain.
- **Derivations.** Performance rows per agent and the follow-ups due
  at the query time are folds of the chain — computed by the driver
  for the segment record, and **refolded independently by the
  replay** from the chain alone.
- **Suite discipline.** `MANIFEST__GEN01.json` names every member
  with size + SHA-256 under the ProjectID / funding spine;
  `self_check.py` verifies every member and fails if the intake
  digest, the generator, or the segment is missing or mismatched;
  `FUNDING__STATEMENT.md` states the funding as data.

## Contents

- `intake_gen01.json` — the governing table (owner's answers).
- `check_intake.py` — digest + completeness of the answers as data.
  Prints `INTAKE CONFORMANT`.
- `generate_crm.py` — the generator; emits `generated/crm.json`.
- `crm_engine.py` — the folds the driver performs (admissibility,
  commission, lead state, performance, follow-ups).
- `run_segment.py` — the segment driver; emits
  `crossings/companykv_chain.jsonl` and `segment.json`.
- `run_proof.py` — the replay; verdict line last.
- `self_check.py` / `build_manifest.py` — the suite machinery.
- `segment.json` — the segment of record: intake and CRM digests,
  the chain head, the refusal, the commission the rule produced, the
  derivations at the query time, the final lead stages, the verdict.
- `expected_result.json` — the expected verdict and check list.
- `demo.md` — the segment in Demo Library summary form.

## Run

```
python3 check_intake.py
python3 generate_crm.py
python3 run_segment.py
python3 build_manifest.py
python3 self_check.py
python3 run_proof.py     # prints per-check results; verdict line last
```

## Limits, on the face

- **Fixture grade.** One fixture company, five leads, one sale. It
  proves the generation, the governed operation, and the derivations
  — not any production CRM.
- **A business change is a new intake generation.** The CRM is never
  edited to follow the business; the owner answers again, a new CRM
  generation derives, and the old one stands as filed. Nothing in
  this package mutates an intake or a generated CRM in place.
- **What is not claimed here:** installation into a live CompanyKV.
  That installation — the generated CRM standing in a real company
  KV, its acts on that KV's chain — is the build work this proof
  specifies, not work this segment performs.
- The fixture's EOS answer is an answer *in the EOS form* — grounded
  in the CRM chain, citations recorded and recomputed by the replay.
  The EOS stage proof itself is W-2's segment, a separate package;
  this one stands on its form, not on its proof.
