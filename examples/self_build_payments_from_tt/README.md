# PAYMENTS PROOF GEN 01 — payments in a KV, proven the way the stages are proven

An SDK Demo Library entry, in the library's form: a claim in segment form.
An initial state, a final state, and the receipted crossings between them.
The replay is the verification; the claim is exactly as large as the segment
reaches, and no larger.

This package discharges the **payments-in-kv** line of the capability census
(QUEUE__WORK__COMPANY__KV__CAPABILITY__PROOFS__01, GEN 08): paid
verify_membership binding, purchase containment, pre-act cost estimates, and
the free-tier transfer allowance — the four parts of the census proposal,
exercised as one payments pass over a fixture KV's own chain.

## The claim

Payments in a KV are **receipted acts on the KV's own chain**, under three
gates and one derivation. A **purchase** is appended only against a standing
**pre-act cost estimate** and only within its amount — containment is
checked at the append and **re-derived at every replay**, so a chain carrying
an over-estimate purchase is non-conformant however its hashes verify. A
**verify_membership binding** stands only on a **settled payment pair**: the
binding cites the settlement, the settlement cites the payment, and an
unsettled payment binds nothing. A **free-tier transfer** crosses only
within the holder's allowance, which is **never stored** — it is derived at
query time as grants minus transfers, so it cannot disagree with the chain.
Refused acts append nothing and stand in the act log with their codes: the
chain's silence and the log's record are the two halves of the evidence.

## The governing elements (`payments_table_gen01.json`)

Eight rows across four aspects — ESTIMATE, CONTAINMENT, PAID_BINDING,
FREE_TIER — each row digest-pinned, the table digest
`sha256:431deffb…` computed over the row digests in the stage pattern.
`python3 check_table.py` prints `TABLE CONFORMANT`.

## The segment

- **Initial state.** No instance and no payments state. The governing
  record is the payments table; the battery opens one fixture KV chain
  (ShopKV, a company KV owned by Alice).
- **The crossings.** Thirteen acts from one generated instance. An
  estimate of 2500 contains a purchase of 2400; a second estimate of
  1000 refuses a purchase of 1200 (CONTAINMENT_BREACH) and is not
  consumed by the refusal; a purchase citing no estimate is refused
  (NO_ESTIMATE). A verify_membership fee is paid, a binding attempted
  against the still-unsettled payment is refused (PAYMENT_NOT_SETTLED),
  the payment settles, and the binding then stands on the pair. A 500
  free-tier allowance carries transfers of 300 and 200; the 250
  attempted between them exceeds what remains and is refused
  (ALLOWANCE_EXCEEDED).
- **Final state.** Ten chain entries. Every standing is a derivation:
  estimate P1 consumed by its purchase, P2 standing, Carol BOUND,
  Dave's allowance at 0 — none of it stored on the chain.

## The bounds

Fixture grade. The chain is a small standing record built for this proof;
amounts are fixture micro-units and no real value moved. The settlement
leg is a fixture entry standing for a rail's settled crossing, not a
settled crossing itself — production payment bindings (a real rail
settlement, consumed for example by the anchor service's paid-issue
form) stand on their own evidence under their own items. The claim
reaches exactly the act grammar: the estimate gate, containment at
append and at replay, the settled-pair binding, the derived allowance,
and the refusal behavior.

## Verify

```
python3 check_table.py     # TABLE CONFORMANT
python3 run_battery.py     # regenerates the segment
python3 replay_segment.py  # PAYMENTS REPLAY: MATCH (11/11)
```

Standard library only, no network.
