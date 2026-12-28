# Failure specimen F-01 — silent truncation at the write

Demo Library specimen for StegLearn's Failure Series
(Detection and Remediation), lesson F-01,
*The Cut Nobody Announced*
(steglearn.stegverse.org/failure-silent-truncation).

The specimen of record: until the cure of 2026-12-23 the anchor
writer kept the first 200 characters of every label and
discarded the rest, with no error, no marker and no receipt.
Anchor chain entry 324 stops at `segment.manifest_sha25`; its
twin, DCAC entry 30, carries the same digest and the full 218
characters. Replay recomputed the chain to MATCH, because
replay reads what was written and has no access to what was
meant. The mapping `TRUNCATED__LABELS__MAPPING__01` gives the
full text for the labels recoverable from their twins and
names the ones whose full text is not on the record.

This directory carries the experiment:

- `label_writer.py` — the truncating writer (the failure,
  reproduced), the twin comparison (the detection), the
  record-only indications (graded INDICATION, never a
  verdict), the full writer and the mapping (the remediation).
  The label texts are the public record, copied from
  StegVerse-Labs/Site `recheck/projection`.
- `test_label_writer.py` — the proof suite: the writer cuts
  without a sign and replay still returns MATCH; pair 324/30
  is CUT at character 200 with `6; span in entries` lost; pair
  326/31 is INTACT; a label with no twin gets NO_TWIN and no
  lost text; an honest label at the limit is flagged by the
  indications and a cut at a sentence end is not; the mapping
  restores what a twin holds, names what it cannot speak for,
  and edits nothing already filed.
- `validate.sh` — runs the suite (the catalog step).

The lesson's open question stands open here too: the specimen
claims no detection of a cut from the truncated record alone.

No key material, no network, no chain writes.
