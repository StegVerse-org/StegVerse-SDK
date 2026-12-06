# Demo — the header as a derivation

Run from this directory:

```
python3 run_battery.py
python3 replay_segment.py
```

What you will see: the table checks pass; a holder's header is derived
over five KV records — three rows where his standing is in force, each
with a different role; two named exclusions where it is not; the role
in force following his selection across three renders while his rows
never change; a second holder deriving a different header from the
same records; and a superseding grant changing the next render with
no header-side update at all. The replay closes on
`HEADER REPLAY: MATCH`.

The one idea to take away: the header remembers nothing. Everything it
shows is the faced records, read at the moment of the render — which
is why it can never show an affiliation that does not stand.
