# Deterministic Audit Engine

The audit engine recomputes submitted records without network access or secret
inputs. Its supported record kinds are `hash_chain`, `ledger`, and
`state_transition_log`; schemas and required fields are declared in
`stegverse.deterministic_audit.RECORD_SCHEMAS`. Each record carries the exact
`stegverse.deterministic-audit.rules.v1` version and the invariants to check.
Unknown record kinds return `NOT_ALLOW`. Supported records receive four
separate results: replay determinism, invariant preservation, schema
adherence, and causal chain integrity.

An audit run contains the input digest, rule-set version, all four results, a
determination, and a deterministic construction/verification receipt pair.
The receipt pair is a public recomputable record, not an external signature or
an assertion that an anchor-chain establishment has occurred.

## Replay the published run

From the repository root:

```sh
python -m stegverse.deterministic_audit verify evidence/deterministic-audit/public-run.json
```

The verifier reads only the record and run included in that file, recomputes
the determination and receipt pair, and exits nonzero if the published run
differs. The specimen contains synthetic state references and no personal
information.

To audit another JSON record and emit a public bundle:

```sh
python -m stegverse.deterministic_audit audit record.json > published-run.json
python -m stegverse.deterministic_audit verify published-run.json
```

## Paid crossing

`record_paid_determination` accepts a payment receipt reference and a
caller-supplied settlement verifier. Only a verifier returning exactly
`True` permits the run to be recorded through
`stegverse.chain_carry.record_crossing`; the crossing binds the receipt
reference in its existing origin/destination pair. The amount is `0.015 USDT`.
Missing or failed settlement verification is reported as
`SETTLEMENT_VERIFICATION_FAILED`; a crossing write failure is
`CROSSING_RECORDING_FAILED`. A bound reference is not itself proof of
settlement. This SDK does not implement or claim an external payment-rail
verifier.

The coordinator must establish the anchor-chain records using the existing
anchor machinery. The deterministic receipt pair and public input are enough
to recompute the run, but do not claim that an external anchor was established.
