# Failure specimen F-05 — the state nobody advances

Demo Library specimen for StegLearn's Failure Series
(Detection and Remediation), lesson F-05,
*Submitted Is Not Settled*
(steglearn.stegverse.org/failure-stuck-state).

The specimen of record: PAIR-000311 on the Base endpoint
chain was written on 14 December 2026 with its settlement
PENDING, and its transfer was broadcast and recorded
SUBMITTED ten seconds later (PAIR-000312, entry 893). No leg
read the on-chain receipt, so the record said SUBMITTED for
nine days, fifteen hours and six minutes, until PAIR-000671
(entry 1611) recorded it SETTLED on 23 December. Twenty
crossings stood SUBMITTED that day, the oldest since
19 November. Every entry was accurate. The failure was the
entry that was never written.

This directory carries the experiment:

- `state_census.py` — the public record (every settlement
  entry of every crossing that was ever SUBMITTED, copied
  from StegVerse-Labs/Site
  `chain8374/projection/export.ndjson`), the census by
  presence, the census by age against a bound (the
  detection), the two idle checks, and the confirmer leg that
  appends an outcome and edits nothing (the remediation).
- `test_state_census.py` — the proof suite: the record's
  values are what the lesson states; presence gives the same
  answer for a record seconds old and one a month old; age
  names all twenty against a bound of one hour and names a
  healthy moment in flight; the bound is a judgment and moving
  it moves the verdict; the confirmer advances all twenty,
  leaves every earlier entry as written, leaves a crossing
  without a receipt standing, records a failed receipt as
  failed, and writes nothing on a second run.
- `validate.sh` — runs the suite (the catalog step).

One part is a model, not a copy. The failure register states
that the endpoint's idle check counted SUBMITTED as settled.
That check is not on the public chain, so
`idle_check_as_failed` reproduces the stated behaviour only.
The confirmer here takes its receipts as an argument; it reads
no chain.

No key material, no network, no chain writes.
