# Failure specimen F-34 — the well-formed wrong name

Demo Library specimen for StegLearn's Failure Series
(Detection and Remediation), lesson F-34,
*The Well-Formed Wrong Name*
(steglearn.stegverse.org/failure-wrong-name).

The specimen of record is anchor chain entry 300 and DCAC
entry 9: the BNB rail named at `bnbchain.stegverse.org`, a
plausible, perfectly formed hostname with no DNS record
behind it. The rail answers at `bnb.stegverse.org`. Both
chains replayed to MATCH — replay verifies linkage, not
whether a name inside an entry resolves to anything — and no
form check can catch this class, because the wrong name and
the right name have the same shape. The corrections at anchor
chain 323 and DCAC 29 bind the answering name on both chains.

This directory carries the experiment:

- `names.py` — the hostname form predicate (necessary, and
  blind to this class), the resolver abstraction with an
  offline table implementation standing in for DNS, the
  probe, the reader-side resolution check, and the
  correction binding.
- `test_names.py` — the proof suite: the wrong name passes
  the form check; the form check alone flags nothing in the
  specimen set; the resolution check flags exactly the
  non-resolving record, and a resolving-but-silent name
  besides; the correction binds the answering name and
  leaves the filed record untouched.
- `validate.sh` — runs the suite (the catalog step).

No key material and no chain writes: the resolver table is
the lesson's miniature of the live act — in the world, the
check is a real DNS lookup and a probe of the answering
face — and the specimen is the record/resolver pair and its
predicates, in miniature.
