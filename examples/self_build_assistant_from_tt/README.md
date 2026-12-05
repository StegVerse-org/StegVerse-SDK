# ASSISTANT STAGE PROOF — GEN 01

The stage proof for **W-3** of `QUEUE__WORK__COMPANY__KV__CAPABILITY__PROOFS__01`
(the AI Assistant proof), built in the ladder's manner: governing elements as
a digest-pinned table, a generator, a deriver, a replay driver, a segment,
and expected results. Standard library only.

## The claim being proven

The Assistant's rundown — its account of its own acts and standing — is a
**derivation from its receipt chain at query time, not a stored state**: the
same rundown recomputed from the chain alone equals the rundown the surface
presents, at any point in the chain's growth.

This formalizes the production derivation of record (Build 34,
`kv-workspace-app/run.py` `_rundown`): *"The rundown is the record, read;
nothing is stored."*

## Contents

- `assistant_table_gen01.json` — the governing elements as data: the act
  classes, and the derivation rules (select receipt+assistant; ordered
  category rules — `*_refused` or `refs.result=refused` → blocked,
  `eos_query` → report, else work; headline = summary or act_kind; items
  newest first; standing `head_seq` and `new_count` as folds). Pinned by
  `table_digest` (SHA-256 over the canonical table body).
- `check_table.py` — recomputes the digest and verifies the rules are
  complete as data. Prints `TABLE CONFORMANT`.
- `generate_chain.py` — the deterministic fixture act script (13 acts in
  two tranches) exercising every act class and every rule, emitted as a
  hash-linked chain in the ecosystem grammar (SHA-256 over canonical JSON
  `{seq, prev, payload}`, first prev `GENESIS`) at
  `crossings/assistant_chain.jsonl`.
- `derive_rundown.py` — the blind deriver: reads **only** a chain file (or
  prefix) and the table, evaluates the rules from the table as data, and
  emits the rundown as canonical JSON.
- `run_proof.py` — the driver. It plays both sides from the same acts: the
  surface side appends acts and records the presented rundown (a fold
  mirroring the production `_rundown`) at four checkpoints — genesis
  (T=0), mid-chain (T=5), full chain (T=10), and after growth (T=13) — and
  the blind side re-derives from prefixes alone and compares **byte for
  byte**. Tamper controls mutate one act payload in a copy: the chain
  replay must report `NON_MATCH` and the re-derived rundown must diverge.
  Writes `segment.json`; final line is the verdict.
- `segment.json` — the segment of record: initial state, per-checkpoint
  chain heads and rundown hashes, tamper results, final state, verdict.
- `expected_result.json` — the expected verdict and check list.

## Run

```
python3 check_table.py
python3 generate_chain.py
python3 run_proof.py     # prints per-check results; verdict line last
```

## Limits, on the face

- **Fixture grade.** The chain is a 13-act fixture exercising every rule of
  the table; it is not the production Assistant's chain, and no production
  act is reproduced in it.
- **What is proven** is the derivation: table-driven re-derivation from the
  chain alone reproduces the surface rundown byte-for-byte at every
  checkpoint, and tampering is detected both by replay and by divergence.
- **What is not claimed here:** that the production Assistant conforms to
  this proven derivation on its real chain. That is verified by pointing
  the same deriver at the production chain — separate lane work, not part
  of this segment.
