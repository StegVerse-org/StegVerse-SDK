# Failure specimen F-04 — a fork from concurrent writers

Demo Library specimen for StegLearn's Failure Series
(Detection and Remediation), lesson F-04,
*Two Children of One Entry*
(steglearn.stegverse.org/failure-concurrent-writers).

The specimen of record: on 2026-12-09 a resident instance of
the 8374 endpoint still held entry 444 as its head after two
more entries had been written by another path. It appended its
own 445 and 446 from the same parent. Lines 445 and 447 of the
public export are both children of line 444, and every hash on
both branches recomputes. The head guard (PAIR-000126) closed
the writer side; PAIR-000127 declared the fork, and the public
verifier prints it as accounted.

This directory carries the experiment:

- `chain_writers.py` — the unguarded writer (the failure,
  reproduced), the linear replay that says too little, the
  link-following fork finder (the detection), and the guarded
  writer (the remediation). The record lines are copied from
  StegVerse-Labs/Site `chain8374/projection/export.ndjson`:
  links, stored indexes and pair ids only.
- `test_chain_writers.py` — the proof suite: two stale heads
  fork the chain while every hash recomputes, even under a
  lock; linear replay cannot tell a fork from a damaged link;
  following links names the parent and both branches; an index
  gap is not a fork; the guard moves to the file's head, or
  refuses when the file is behind or its last line is torn;
  and a filed fork is left standing.
- `validate.sh` — runs the suite (the catalog step).

What the specimen does not claim: which branch is the right
one. That takes a declaration on the record, not a hash.

No key material, no network, no chain writes.
