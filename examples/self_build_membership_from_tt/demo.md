# Demo — knock, admission, and derived standing

Run from this directory:

```
python3 run_battery.py
python3 replay_segment.py
```

What you will see: the table checks pass; five parties knock at a
fixture org; the owner grants one of them membership and then a higher
role, declines one on the record, leaves one standing at KNOCKED, and
revokes one after granting her; two gated admission attempts are
refused without touching the chain. The replay re-derives the whole
roster from the chain alone — MEMBER, REFUSED, KNOCKED, REVOKED — and
regenerates the segment byte-identically, closing on
`MEMBERSHIP REPLAY: MATCH`.

The one idea to take away: nobody is a member because a roster says so.
They are a member because a grant stands on the org's own chain, and
the roster is just that chain, read.
