# Failure specimen F-02 — the placeholder that passed

Demo Library specimen for StegLearn's Failure Series
(Detection and Remediation), lesson F-02,
*The Placeholder That Passed*
(steglearn.stegverse.org/failure-placeholder-as-data).

The specimen of record is anchor chain entry 333 (2026-12-24):
a segment close issued with its manifest field carrying the
literal `e37f676bPLACEHOLDER`. Replay recomputed the chain to
MATCH — replay verifies linkage, not the form of the fields
inside an entry — and no check tested the field's form. The
correction at entry 334 binds the true manifest hash; the
writer's form guard (cure round 3, wave B) is the standing
remediation.

This directory carries the experiment:

- `segment_close.py` — the form predicate (the detection), the
  unguarded writer (the failure, reproduced), the guarded
  writer (the remediation, with refusals receipted), and the
  correction binding.
- `test_segment_close.py` — the proof suite: the placeholder
  fails the form; a 63-character field fails on length; the
  reader-side check flags exactly the defective close in a
  mixed set; the guarded writer refuses the placeholder and
  the 63-character field and receipts both refusals; a
  well-formed close passes.
- `validate.sh` — runs the suite (the catalog step).

No key material, no network, no chain writes: the specimen is
the writer/reader pair and its predicates, in miniature.
