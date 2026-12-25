# Failure specimen F-37 — the check that has never refused

Demo Library specimen for StegLearn's Failure Series
(Detection and Remediation), lesson F-37,
*The Check That Has Never Refused*
(steglearn.stegverse.org/failure-untested-check).

The specimen of record is assessment round 3, finding R3-02
(Claude, with ChatGPT's verifier_coverage): the published
recheck verifier replayed the Base endpoint chain's middle
and checked the links, but it was blind to the chain's
genesis termination and to its entry count, and its file
mode could exit 0 over gaps. A shortened chain, a re-based
chain, a copy with pieces missing — each could pass, because
the verifier had never been built to refuse them. Cure round
3 wave C rebuilt the verifier (published SHA-256 from
e60a442b… to 09fc573f…) with the ends inside the verdict —
genesis termination and branch reachability, close-span
floors, twin presence, published-manifest consistency — and
proved the cure with a negative suite: eight doctored inputs
(Base minus 1, minus 600, minus last 5, minus genesis, minus
branch, DCAC truncated, manifest altered, doctored live
export), each refused with exit 1 for its intended reason,
while the genuine runs exit 0. Twin close AC 351 / DCAC 54.

This directory carries the experiment in miniature:

- `verifier.py` — the six-entry chain of the lesson (rule:
  hash = SHA-256 of prev + newline + text, from a genesis
  link of 64 zeros), `verifier_middle` (links only — the
  historical check list), `verifier_ends` (genesis, links,
  count, head — the wave C form), the three doctored
  variants, and the negative suite as data.
- `test_verifier.py` — the proof suite: the intact record
  passes both verifiers and is the lesson's chain (anchor
  6594b118…); the truncated record passes the middle verifier
  and is refused by the ends verifier on count; the
  genesis-dropped record passes the middle verifier and is
  refused on genesis termination; the altered text is
  refused by both at the broken link; and the negative suite
  as data is executed end to end.
- `validate.sh` — runs the suite (the catalog step).

No key material, no network, no chain writes: the specimen
is the pair of check lists and the records they are fed.
