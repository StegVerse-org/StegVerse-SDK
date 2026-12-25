# Failure specimen F-29 — the check that condemns the valid form

Demo Library specimen for StegLearn's Failure Series
(Detection and Remediation), lesson F-29,
*The Check That Condemns the Valid Form*
(steglearn.stegverse.org/failure-check-condemns-form).

The specimen of record is PAIR-000144 on the 8374 endpoint
chain (diagnosed in CHAIN_GAP_DIAGNOSIS__01, 2026-12-13): the
pair carried two changelog well-formedness problems no cure
pair was permitted to divert, because the chain's content was
undamaged — every entry hash recomputed and the terminal
anchor matched — and the contributor stood behind his form.
The mismatch lived in the check's definition of well-formed,
and the chain reached MATCH by a verifier check-form
amendment carried into the chain as a RULE_CHANGE. The second
specimen is the anchor writer's twin-close digest form,
refused by the writer's own continuity rule and cured by
twin-close schema v2.1. In both, the rule moved; the data did
not.

This directory carries the experiment:

- `data.py` — the contributor's changelog entry (two fields,
  rule and date) with its SHA-256, plus a wrong-hash entry, a
  tampered-text entry, and a missing-field entry. The data of
  record: the amendment must not touch a byte of it.
- `rule_v1.json` — the check as it stood: three fields,
  authority, rule, date.
- `rule_v2.json` — the amendment: two fields, declaring the
  version it amends and that it is carried as a RULE_CHANGE.
- `checker.py` — the two predicates, separately named:
  integrity (the hash recomputes) and form (the fields match
  the governing rule version), so a refusal says which kind
  it is.
- `test_checker.py` — the proof suite: the entry's hash
  recomputes; v1 refuses it on form alone while its integrity
  passes; v2 accepts it; v2 still refuses a wrong hash, a
  tampered text, and a missing field; and the data file's
  SHA-256 is identical before and after the amendment.
- `validate.sh` — runs the suite (the catalog step).

No key material, no network, no chain writes: the specimen is
the checker, its two rule versions, and the data they govern,
in miniature.
