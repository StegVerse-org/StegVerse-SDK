# Failure specimen F-28 — the probe admitted

Demo Library specimen for StegLearn's Failure Series
(Detection and Remediation), lesson F-28,
*The Probe Admitted*
(steglearn.stegverse.org/failure-probe-admitted).

The specimens of record are anchor chain entries 9 and 11
(2026-12-05). Entry 9, filed at 12:16:57Z, carried the null
digest — 64 zero characters — under the label "route probe -
invalid digest, must refuse", payment standing NONE. The
label said refuse; the door admitted it, because fail-closed
input validation did not yet stand. Entry 11, filed at
12:30:12Z the same day from a CC-A finding, is the additive
correction; entry 9 stands as filed.

This directory carries the experiment:

- `anchor_writer.py` — the reader-side census (the
  detection: entries whose own terms condemn them — null
  digests, probe markers, empty referents standing as
  content), the unvalidated writer (the failure, reproduced),
  the fail-closed writer (the remediation's first half, with
  refusals receipted), and the correction binding.
- `test_anchor_writer.py` — the proof suite: the null digest
  passes the F-02 form check and must still be refused; the
  unvalidated door admits the probe; the census flags entry 9
  in a mixed set and leaves the correction entry unflagged;
  the fail-closed door refuses the null digest and an empty
  referent with the failed predicate named, and admits the
  genuine digest.
- `validate.sh` — runs the suite (the catalog step).

No key material, no network, no chain writes: the specimen is
the door and the census, in miniature.
