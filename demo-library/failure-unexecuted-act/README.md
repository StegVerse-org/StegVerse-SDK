# Failure specimen F-35 — the act recorded but not executed

Demo Library specimen for StegLearn's Failure Series
(Detection and Remediation), lesson F-35,
*The Act Recorded but Not Executed*
(steglearn.stegverse.org/failure-unexecuted-act).

The specimen of record is the refund at 4LPH4 chain sequence
66 (2026-12-24): the refund of pair 4LPH4-CROSSING-0007,
15,000 base units of USDT (asset
TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t), stood recorded on the
chain while the on-chain return of the funds had not
happened. The chain replayed to MATCH — replay recomputes
the record against itself, and the divergence lived between
the record and the world. Cure round 2 executed the return
on-chain at block 89,141,403, and the rail was then closed
at its executed head (chain4 at 74 entries; the close at
anchor chain 344 / DCAC 48).

This directory carries the experiment:

- `refund.py` — the two accounts of the lesson: a
  hash-chained record (`record_refund` appends the claim
  and touches nothing else) and a world of balances and
  executed transactions (`execute_return` is the only act
  that moves it); the reader-side `divergence_check`, which
  holds every recorded refund against the world's return
  transactions; and `confirmed_head`, the head a close may
  certify — none while a divergence stands, the record's
  head once the world confirms.
- `test_refund.py` — the proof suite: recording leaves the
  world untouched and the record replaying clean; the
  divergence check flags exactly the unexecuted refund,
  naming its amount and pair; execution moves the balance,
  appends the return transaction at the specimen block, and
  clears the divergence; executing without a recorded
  refund, or twice, refuses; the record's head is not the
  confirmed head before execution and is after it.
- `validate.sh` — runs the suite (the catalog step).

No key material, no network, no chain writes: the specimen
is the record/world pair and its predicates, in miniature.
The world here is a miniature of the real check — a balance
and transaction lookup on the Tron chain.
