# GENESIS BINDING PROOF — GEN 01

The stage proof for the **seed rule**, a cure generation under
`QUEUE__WORK__COMPANY__KV__CAPABILITY__PROOFS__01` following the
principal's correction of 2026-12-05:

> *"The Assistant is meant to be built with the KV build by seed. Same
> genesis receipt bifurcated and bound. And the KV node. Same thing."*

Built in the ladder's manner: governing elements as a digest-pinned
table, a generator, a replay, a segment, and expected results.
Standard library only.

## The claim being proven

Components built with a KV build — the Assistant, the KV node — are
**not born independently**. One genesis receipt, the KV build's
genesis, bifurcates: each component's chain begins from that same
genesis, and a bifurcation receipt binds each branch to the genesis.

A branch's internal replay `MATCH` is therefore **not its standing**.
Its standing is the conjunction: branch replay `MATCH` **and**
bifurcation receipt recompute **and** genesis equality. A foreign
branch can be internally perfect and still hold no standing in the
build — the tamper controls prove exactly that.

## The construction

- **Genesis.** The KV trunk chain's first entry is the genesis
  receipt. Its hash under the chain grammar is the **genesis
  digest** — the single value every branch of the build hangs from.
- **Branches.** The ASSISTANT and NODE chains each begin with
  `prev = ` the genesis digest — **not** the string `GENESIS`. That
  shared root is the point of the construction: where an ordinary
  chain starts from a constant, a bound branch starts from its build's
  birth receipt.
- **Bifurcation receipts.** One per branch, recorded on the trunk,
  binding `{genesis digest, branch role, branch root}`, where the
  branch root is the hash of the branch chain's first entry. The root
  depends only on the genesis and the branch's first act, never on the
  bifurcation receipt itself, so the binding is not circular.
- **Branch identity.** `identity = sha256(genesis_digest | branch_role)`
  — the StegNode production identity cure
  (`identity_binding = sha256(table_digest | birth act)`) with the
  genesis as the birth act. Identity is a derivation, never a mint.
- **Grammar.** Every chain uses the ecosystem hash rule: entry =
  `{seq, prev, hash, payload}`; hash = SHA-256 over canonical JSON of
  `{seq, prev, payload}` (sorted keys, separators `(',',':')`,
  `ensure_ascii=False`).

## Contents

- `binding_table_gen01.json` — the seed rule as data: one genesis per
  KV build, the bifurcation binding, the branch identity derivation,
  the branch first-prev rule, and the verification rule with its named
  failed predicates (`GENESIS_MISMATCH`, `BIFURCATION_MISSING`,
  `BIFURCATION_RECOMPUTE`). Pinned by `table_digest`.
- `check_table.py` — recomputes the digest and verifies the seed rule
  is complete as data. Prints `TABLE CONFORMANT`.
- `generate_build.py` — the deterministic fixture build: the genesis
  receipt, the two branch chains (the Assistant branch carries the
  W-3 fixture act script verbatim), the bifurcation receipts, and the
  trunk acts, emitted at `crossings/{kv,assistant,node}_chain.jsonl`.
- `run_proof.py` — the replay. Re-derives the genesis, replays every
  chain, recomputes both bifurcation receipts and both branch
  identities, runs the binding check on both branches, derives the
  W-3 rundown from the bound Assistant branch, and runs the tamper
  controls. Writes `segment.json`; final line is the verdict.
- `w3/` — the W-3 deriver and governing table, **byte-identical**
  copies of `~/workspace/assistant-proof/derive_rundown.py` (sha256
  `d5e16bc1…63c`) and `assistant_table_gen01.json` (sha256
  `f43d0c12…611`). The bound branch is in the W-3 fixture grammar, so
  the deriver runs on it unchanged.
- `segment.json` — the segment of record: the genesis digest, each
  chain's file, entries, root, and head, the branch identities, the
  rundown derived from the bound branch, the tamper results, verdict.
- `expected_result.json` — the expected verdict and check list.

## Run

```
python3 check_table.py
python3 generate_build.py
python3 run_proof.py     # prints per-check results; verdict line last
```

## Limits, on the face

- **Fixture grade.** The build is a fixture: one KV build, two
  branches, a handful of acts per chain. It proves the seed rule's
  construction and its verification, not any production build.
- **What is not claimed here:** that production KV builds birth their
  Assistant and node this way today. The W-3 GEN 01 Assistant proof,
  in particular, generated its chain from the string `GENESIS` as an
  independent chain — that is the defect this cure names. Migrating
  the real KV builds (and re-issuing the Assistant proof as a bound
  branch generation) is the build work this proof specifies, not
  work this segment performs.
- The Assistant branch's acts are a fixture script; no production act
  is reproduced in it.
