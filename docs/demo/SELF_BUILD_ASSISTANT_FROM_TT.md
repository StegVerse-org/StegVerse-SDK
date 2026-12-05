# DEMO — ASSISTANT STAGE PROOF GEN 01

Claim in segment form: the Assistant's rundown is a derivation, not a state.

- **Initial state:** empty chain, head `GENESIS`; the surface rundown is
  `{kv_id, items: [], head_seq: 0, new_count: 0}`.
- **Crossings:** 13 receipted acts in two tranches (work, answered
  questions, both blocked forms, member-side and non-receipt entries that
  must never fold), then a growth tranche of 3 more.
- **Final state:** the rundown at T=13 — 10 items (4 work, 3 report,
  3 blocked), newest first, `head_seq` 13 — recomputed blind from the
  chain prefix alone and equal, byte for byte, to the rundown the surface
  recorded as it appended.
- **The replay is the verification:** `run_proof.py` re-derives at
  genesis, mid-chain, full chain, and after growth; a one-word tamper in
  a single act payload breaks the chain replay (`NON_MATCH`) and moves
  the re-derived rundown off the recorded one.

Verdict: `ASSISTANT STAGE REPLAY: MATCH` (see `segment.json`).
