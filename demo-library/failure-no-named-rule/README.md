# Failure specimen F-31 — the act under no named rule

Demo Library specimen for StegLearn's Failure Series
(Detection and Remediation), lesson F-31,
*The Act Under No Named Rule*
(steglearn.stegverse.org/failure-no-named-rule).

The specimen of record is anchor chain entry 292
(2026-12-18): the CURE-2 adoption. The 291 payloads before it
carried a digest, a label, and a payment — no governing_rule,
no back_reference, no reopening_condition; the writer's rule
was implicit, and an act that names no rule cannot be graded
against one. Entry 292 anchors the dated rule artifact
ANCHOR__WRITER__RULE__01 (digest
626b4959a9f953dbe728a7c1c0ac73f8a42f3e9d5f4b18c8505e77c8144070a9)
and is the first entry under the named rule; under CURE-2 the
writer loads the artifact from its own record and verifies
its SHA-256 against its pin before naming it. The 4LPH4
writer still records its governing rule as ABSENT_NAMED.

This directory carries the experiment:

- `ruled_writer.py` — a dated rule artifact and its pin, the
  ruled writer (the remediation: verify the artifact against
  the pin, then write entries carrying all three fields;
  refusals receipted), the pre-rule entry form (the failure,
  reproduced), and the reader-side absence check (the
  detection).
- `test_ruled_writer.py` — the proof suite: the pinned digest
  is the artifact's real SHA-256, recomputed in the test; the
  pin is well-formed; ruled entries carry all three fields
  and name the rule; a stated absence (ABSENT_NO_REFERENT)
  stands in the field; a tampered artifact and a wrong pin
  are both refused, with the refusal receipted; the reader
  check flags exactly the pre-rule entries and names the
  three missing fields.
- `validate.sh` — runs the suite (the catalog step).

No key material, no network, no chain writes: the specimen is
the writer/reader pair and its predicates, in miniature.
