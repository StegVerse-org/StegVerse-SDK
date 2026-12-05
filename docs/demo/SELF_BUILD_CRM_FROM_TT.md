# DEMO — CRM CAPABILITY PROOF GEN 01

Claim in segment form: a CompanyKV CRM, generated from the owner's
intake, operated by the Assistant, answered by EOS.

- **Initial state:** empty CompanyKV chain, head `GENESIS`; one
  intake record — the owner's answers — standing as the governing
  table (three units, six pipeline stages, four agents, commission
  rules, cadence, automation rules), digest-pinned.
- **Crossings:** the CRM is generated from the intake alone and the
  generation is receipted on the chain against the intake digest;
  five leads are created across the three units and advance under the
  generated transition table; one out-of-table transition
  (`contacted → won`) is attempted and refused with
  `TRANSITION_NOT_ADMISSIBLE`, the lead unmoved; automation rules
  fire on their stages; a $2,500.00 sale closes in North Retail and
  its commission crossing is receipted — 10% rule, 70/30 split:
  $250.00 total, **$175.00 paid out to the agent** as the crossing's
  destination action, $75.00 to the house; an EOS-style answer about
  the pipeline is recorded with citations into the chain.
- **Final state:** the chain replays; performance rows per agent and
  the follow-ups due at the query time (two: one lead standing in
  `contacted` past its 3-day cadence, one in `new_lead` past its
  2-day cadence) are derivations the replay refolds from the chain
  alone; the commission is recomputed from the intake rule, not
  copied from the crossing.
- **The replay is the verification:** `run_proof.py` regenerates the
  CRM byte-identically, replays the chain, re-judges every
  transition, recomputes the money, refolds both derivations, and
  checks the answer's citations.

Verdict: `CRM STAGE REPLAY: MATCH` (see `segment.json`).
