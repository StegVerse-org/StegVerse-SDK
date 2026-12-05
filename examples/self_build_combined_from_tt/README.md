# COMBINED PROOF — GEN 01 (CRM + Assistant + EOS in one CompanyKV)

The stage proof for **W-4** of
`QUEUE__WORK__COMPANY__KV__CAPABILITY__PROOFS__01` — the first
combined proof. It stands on W-1 (the CRM proof), W-2 (the EOS
proof), W-3 (the Assistant proof), and the genesis binding segment.

Built in the ladder's manner: governing elements as a digest-pinned
table, a generator, a replay, a segment, and expected results.
Standard library only.

## The claim being proven

A composition of proven capabilities is **not thereby proven**. The
composition is its own segment: a CompanyKV whose Assistant is born
bound to it by seed, operating a CRM generated from its intake, with
EOS answering over the joined record — and the replay verifies the
composition-specific properties, the ones no single part's proof
covers:

- **The binding in situ.** The branch operating this CRM is the
  branch born of this KV's genesis: branch replay `MATCH` **and**
  bifurcation receipt recompute **and** genesis equality, checked
  against the operating chains, not a separate fixture.
- **The mirrors.** Every CRM state act on the KV/CRM chain is
  performed by exactly one receipt on the Assistant branch naming
  that KV entry (`refs.kv_entry`). The two records describe one
  operation, not two — a mirror naming no standing entry, or an act
  with no mirror, breaks the composition.
- **The rundown over the combined work.** The W-3 derivation, run
  blind by the vendored deriver on the bound branch, folds the
  branch's 22 receipts (21 work, 1 blocked) — the composition's own
  acts, not the W-3 fixture script.
- **Cross-record citation.** EOS grounds over exactly two records
  (`RECORD_KV`, `RECORD_ASSISTANT`). Every fragment of every answer
  names its record of origin and recomputes against it. The
  compositional answer — *which follow-ups are due, and what did the
  Assistant do about each* — takes its due set from the CRM chain
  (stages + intake cadence) and its acts taken from the branch;
  **the control withholds each record in turn and shows the answer
  cannot be grounded either way**. Neither record alone answers it.
- **The ungrounded dockets.** A question with no grounding in either
  record is docketed as an open matter, never answered.

## The construction

- **Composition table.** `composition_table_gen01.json` states the
  composition's governing elements as data in four aspects:
  `SEED_BINDING` (genesis, bifurcation, branch identity),
  `CRM_GENERATION` (the W-1 intake, the W-1 generation),
  `ASSISTANT_SCOPE` (act scope, governance, rundown), and
  `EOS_GROUNDING` (two records, the join rule, the open-matter rule).
  Digest-pinned; `check_table.py` verifies coverage and digests.
- **One genesis, two records.** The KV/CRM chain opens with the
  genesis receipt; the Assistant branch begins with `prev = ` the
  genesis digest — **not** the string `GENESIS` — and a bifurcation
  receipt on the trunk binds `{genesis digest, branch role, branch
  root}`. Branch identity is `sha256(genesis_digest | ASSISTANT)`.
- **The CRM.** Generated from the W-1 intake by the vendored W-1
  generator: the same intake digest (`sha256:7b3e9b1…6c87`) and the
  same generated CRM digest (`sha256:da8e0c3b…e245`) as the W-1
  segment. The segment runs the W-1 operation shape on the bound
  construction: five leads across three units, governed transitions,
  the `contacted → won` refusal (`TRANSITION_NOT_ADMISSIBLE`, lead
  unmoved), the $2,500 North Retail sale, and its commission crossing
  (10% rate, 70/30 split: $250.00 total, $175.00 to the agent as the
  payout destination action), recomputed from the intake in replay.
- **The asymmetry, stated.** CRM *state* acts receipt on the KV/CRM
  chain and are mirrored on the branch. The Assistant's *working*
  acts — the follow-up taken in response to a derived due set —
  receipt on the branch alone, citing the KV entry that grounds the
  obligation (`refs.due_entry`). That asymmetry is the composition's
  design, and it is exactly what makes the compositional question
  compositional: the obligation derives from one record, the act
  stands on the other.
- **Grammar.** Every chain uses the ecosystem hash rule: entry =
  `{seq, prev, hash, payload}`; hash = SHA-256 over canonical JSON of
  `{seq, prev, payload}` (sorted keys, separators `(',',':')`,
  `ensure_ascii=False`).

## Vendored provenance (byte-identical; hashes verified in replay)

- `vendor/intake_gen01.json` — `~/workspace/crm-proof/intake_gen01.json`,
  sha256 `ccaf117c…20ae`
- `vendor/generate_crm.py` — `~/workspace/crm-proof/generate_crm.py`,
  sha256 `270a0928…afb`
- `vendor/crm_engine.py` — `~/workspace/crm-proof/crm_engine.py`,
  sha256 `9a09dfb5…9735`
- `vendor/check_intake.py` — `~/workspace/crm-proof/check_intake.py`,
  sha256 `dce0d192…0237`
- `vendor/derive_rundown.py` — `~/workspace/assistant-proof/derive_rundown.py`,
  sha256 `d5e16bc1…63c`
- `vendor/assistant_table_gen01.json` — `~/workspace/assistant-proof/assistant_table_gen01.json`,
  sha256 `f43d0c12…611`

## Contents

- `composition_table_gen01.json` — the composition's governing
  elements as data (11 rows, 4 aspects), pinned by `table_digest`.
- `check_table.py` — coverage, row digests, table digest. Prints
  `TABLE CONFORMANT`.
- `generate_build.py` — the deterministic fixture build: genesis,
  branch, bifurcation, the generated CRM, the CRM operation with its
  mirrors, and the follow-up working act; emits
  `crossings/{kv,assistant}_chain.jsonl` and `generated/crm.json`.
- `eos_join.py` — EOS over the joined record: verifies the
  composition table's digest, answers Q-A (RECORD_KV alone), Q-B
  (the join), Q-C (docketed), and writes `segment/answers.jsonl` and
  the derived `segment/docket.json`.
- `run_segment.py` — the segment driver: build + answers + the
  blind rundown derivation; writes `segment.json`.
- `run_proof.py` — the replay: 19 checks, ending in the verdict.
- `segment.json` — the segment of record.
- `expected_result.json` — the expected verdict and check list.

## Run

```
python3 check_table.py
python3 run_segment.py
python3 run_proof.py     # prints per-check results; verdict line last
```

## Limits, on the face

- **Fixture grade.** One fixture CompanyKV (Harbor & Vale Group, the
  W-1 intake), one bound Assistant branch, three questions. It
  proves this composition's construction and verification, not any
  production installation.
- **The composition proven is CRM + Assistant + EOS in one
  CompanyKV.** Other compositions — messaging through projection,
  payments through escrow, any other pairing — are their own
  segments, not corollaries of this one.
- **EOS here answers in the W-2 form** over two records: question
  addressing is by explicit query structure, not natural-language
  resolution; the four depths, Hive modes, and metering of the W-2
  table are not re-exercised — the composition extends W-2's
  grounding rule to two records, and only that extension is proven
  here. The live EOS app is not migrated onto this form by this
  segment.
- **The Assistant branch's receipts are the composition's act
  script** (the W-1 operation shape plus the follow-up working act);
  no production act is reproduced in it.
