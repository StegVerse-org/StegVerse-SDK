# Failure specimen F-30 — the entry a stranger cannot identify

Demo Library specimen for StegLearn's Failure Series
(Detection and Remediation), lesson F-30,
*The Entry a Stranger Cannot Identify*
(steglearn.stegverse.org/failure-unidentifiable-entry).

The specimen of record is the anchor chain's early entries
(sequences 1–32, 2026-12): a digest and a few words each,
written below the detail standard — the standard Zhoran
'Kel's examination questions set, that an entry must carry
enough detail for a reader who was not there to identify
what it binds. The chain replayed to MATCH; replay verifies
linkage, not readability. The cure program
RECORD-SEARCHABILITY-CURES-001 stands on both ledgers:
anchor chain entries 33–64, one additive cure entry per
early entry, and 198 RECORD_SEARCHABILITY_CURE entries on
the 8374 endpoint chain. The originals stand as filed;
nothing was edited.

This directory carries the experiment:

- `entries.py` — the below-standard entry set (a digest and
  a two-word label each, the failure reproduced), the
  stranger test (the detection: what it binds, whose act,
  where the referent stands), cure entries in the additive
  filed form, and the fold a reader now reads.
- `test_entries.py` — the proof suite: the below-standard
  entries fail all three questions while their digests
  verify against their documents; a two-word label is not a
  binding; an at-standard entry passes with no cure; the
  folded read passes after the cures are appended; the
  originals' hashes are byte-identical before and after;
  a cure never overwrites a field the original carries;
  a partial cure still fails.
- `validate.sh` — runs the suite (the catalog step).

No key material, no network, no chain writes: the specimen
is the entry set, the test, and the fold, in miniature.
