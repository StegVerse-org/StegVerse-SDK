# Failure specimen F-32 — the pin that binds the wrong object

Demo Library specimen for StegLearn's Failure Series
(Detection and Remediation), lesson F-32,
*The Pin That Binds the Wrong Object*
(steglearn.stegverse.org/failure-wrong-referent-pin).

The specimens of record are the genesis welds at anchor
chain entries 296–300 (twins DCAC 5–9), which pinned the
genesis terminals of the rails harness service chain — real
hashes of a real chain — as if they were the genesis hashes
of the chains the welds named. Every form check passed; the
referent was wrong. Cure round 2 finding R2-04; the
correction stands at anchor chain 331 (twin DCAC 35), and
its document GENESIS__WELD__CORRECTION__01.md (SHA-256
6b14d9e455b3a247cd4c608f55a851631cc78917b74176384d35707ba17b0765)
is published on the recheck face.

This directory carries the experiment:

- `weld.py` — the StegLearn chain construction (each entry's
  hash is the SHA-256 of the previous hash, a newline, and
  the entry's text; genesis previous hash is 64 zeros), the
  two miniature chains of the lesson exhibit, the weld, and
  `verify_weld`: the detection, recomputing the named
  chain's genesis hash and terminal and comparing the pin
  against them, naming both hashes in its reason.
- `test_weld.py` — the proof suite: the defective pin is the
  harness chain's terminal exactly; it passes the form check
  exactly as a sound pin does, so form cannot catch this
  class; verification of the defective weld fails with both
  hashes named; a weld pinning the named chain's own genesis
  passes; even the named chain's own terminal fails under a
  genesis claim.
- `validate.sh` — runs the suite (the catalog step).

No key material, no network, no chain writes: the specimen
is the weld and its verification, in miniature, over the
same values the lesson exhibit prints.
