# Demo — payments as receipted acts

Run from this directory:

```
python3 run_battery.py
python3 replay_segment.py
```

What you will see: the table checks pass; thirteen payment acts run
against one fixture KV's chain — a purchase contained by its pre-act
estimate, a purchase over its estimate refused without consuming it, a
purchase with no estimate refused outright; a membership binding
refused while its fee is merely paid, then standing once the payment
settles; a free-tier allowance spent down exactly, with the transfer
that would overrun it refused. The replay re-derives every standing
from the chain, catches a forged amount even with every hash
recomputed, and closes on `PAYMENTS REPLAY: MATCH`.

The one idea to take away: nothing about a payment is stored but the
acts themselves. Containment, binding, and allowance are derivations
over the chain — which is why a refused act leaves the state exactly
as it found it, and a settled pair is the only thing that binds.
