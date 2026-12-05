# DEMO — GENESIS BINDING PROOF GEN 01

Claim in segment form: one genesis receipt, bifurcated and bound.

- **Initial state:** empty chains, head `GENESIS`; one governing table
  stating the seed rule as data.
- **Crossings:** a fixture KV build is generated — the trunk chain
  opens with the genesis receipt; the ASSISTANT branch (13 acts, the
  W-3 fixture script) and the NODE branch (3 acts) each begin with
  `prev = ` the genesis digest; two bifurcation receipts on the trunk
  bind each branch's root and derived identity to that genesis; three
  trunk acts follow.
- **Final state:** every chain replays; both bifurcation receipts
  recompute; the W-3 rundown derives from the bound Assistant branch
  (10 items — 4 work, 3 report, 3 blocked — `head_seq` 13); the node
  identity recomputes as `sha256(genesis | NODE)`.
- **The headline control:** a foreign Assistant branch — the same
  acts under a different genesis, its own replay `MATCH` — is
  presented for binding and **fails** with `GENESIS_MISMATCH`.
  Internal consistency is not standing; only the bound branch stands.
  A mutated bifurcation receipt fails its recompute
  (`BIFURCATION_RECOMPUTE`) and breaks the trunk's replay.
- **The replay is the verification:** `run_proof.py` re-derives the
  genesis from the trunk, replays all three chains, and checks the
  full conjunction per branch.

Verdict: `GENESIS BINDING REPLAY: MATCH` (see `segment.json`).
