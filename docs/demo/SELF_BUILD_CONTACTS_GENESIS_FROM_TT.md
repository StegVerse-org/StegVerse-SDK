# DEMO — CONTACTS GENESIS PROOF GEN 01

Claim in segment form: a capability ships as elements and is born by
the act that requires it; a contacts record born that way escalates,
by genesis bound to genesis, into a CRM that inherits it.

- **Initial state:** a fixture KV build installed — trunk genesis
  `39524101…400e7` carrying the shipped register (BUSINESS_CONTACTS,
  INVOICING), the Assistant branch born with the build under the seed
  rule, and a build close recording **no capability genesis anywhere**.
  Shipping is not birth.
- **Crossings:** an ordinary ask on the Assistant branch — *send a
  message to Marta Iversen* — names BUSINESS_CONTACTS, and the
  **contacts genesis** `8c45971b…f844` is generated at that moment,
  bound to the KV genesis, citing the ask's receipt. Six communication
  crossings accumulate (two messages, a referral, an order kept as a
  fact, an invoice kept as a fact — neither fact escalates anything),
  and the contact records fold from the chain alone. Then an invoice
  arrives as a payable to act on: the escalation predicate's first
  match. The **CRM genesis** `de6b8de9…52be` generates bound to the
  contacts genesis, citing the trigger and the inherited state digest;
  the CRM opens with the three contacts as its leads and is generated
  by the W-1 generator from an intake derived from the accumulated
  record. No data is re-entered anywhere. INVOICING, shipped in the
  same register and never required, stands as nothing at close.
- **Final state:** four chains replay; the lineage recomputes
  KV genesis ← contacts genesis ← CRM genesis; the derivation,
  the leads, the intake, and the CRM all re-derive independently.
- **The replay is the verification:** `run_proof.py` regenerates the
  segment byte-identically, re-applies the predicate as written,
  refolds the record, and scans every chain for the bystander's
  genesis.

Verdict: `CONTACTS GENESIS REPLAY: MATCH` (see `segment.json`).
