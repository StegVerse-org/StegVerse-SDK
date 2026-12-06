# Demo — messaging acts on a KV chain

Run from this directory:

```
python3 run_battery.py
python3 replay_segment.py
```

What you will see: the table checks pass, the battery sends three
messages between the fixture KV's two members and refuses two attempts
involving a non-member, and the replay re-derives both inboxes from the
chain alone, confirms every SEND stands paired with its DELIVERY,
confirms no READ act exists anywhere on the chain, catches a tampered
message body, and regenerates the whole segment byte-identically —
closing on `MESSAGING ACTS REPLAY: MATCH`.

The one idea to take away: in a KV, a message is not a row in a chat
database. It is a receipted act on the same chain as everything else the
KV stands on, and reading it is just replaying that chain.
