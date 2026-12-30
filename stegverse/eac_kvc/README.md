# EAC/KVC v1.2 form

The Ecosystem Anchor Chain (EAC) interlaced with every KV Chain (KVC). Stdlib
only. v1.2 only: nothing of v2 is built here.

```python
from stegverse.eac_kvc import EacKvc, verify

form = EacKvc("record")                      # eac.jsonl + kvc-<lane>.jsonl
form.seat("lane-a")
form.open_task("lane-a", "task-1", ["built"])
form.check_out("lane-a", "task-1")
form.meet("lane-a", "task-1", "built")
form.dispose("lane-a", "task-1", "FAIL_CLOSED", mode="completion")
form.enter("lane-a")                         # the four outputs
verify("record")                             # {'verdict': 'MATCH', ...}
```

Conformance: `python3 -m unittest tests.test_eac_kvc_v1_2 -v`

## Rules

- 1 act = 1 receipt = 1 Steg = 1 StegCoin. A chain's Stegs are its length.
- Every act anchors on the EAC. A lane's KVC shares the receipts the lane
  authored or whose fork it carries.
- A segment closes when its length **exceeds** `1 + 2 * open forks`. This is
  tested on each replay-confirmation receipt (`enter`); its author writes the
  closure. The closure writes `NONCE` on every open fork and leaves standing
  determinations in place. The two carry receipts per open fork open the new
  segment; `resume_fork` replays them to the fork's whole history.
- `ALLOW`, `NOT_ALLOW`, `DENY`, `NOT_DENY` come from the carrier or the
  governor named when the task was opened; `DENY` names its authority. Only a
  closure writes `NONCE`.
- `FAIL_CLOSED` alone rejoins a fork, only by its carrier: by `completion`
  (every predicate met) or `exhaustion` (`impossibility` and `resources`
  named). A dependency is a predicate met only by that fork's `FAIL_CLOSED`;
  neither mode rejoins a dependent before its dependency.
- A refused act raises `Refused` with `failed_predicate` and writes nothing.
  Replay applies the same rules to the record.

## Limits

One writer per record directory at a time. Lane names are not authenticated.
A carried fork cannot be handed to another lane. Keep personal information out
of names: receipts are permanent.
