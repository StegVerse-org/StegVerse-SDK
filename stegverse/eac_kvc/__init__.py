"""stegverse.eac_kvc — the EAC/KVC v1.2 form.

The Ecosystem Anchor Chain interlaced with every KV Chain, segment
closure at the Steg equality, and the six-disposition grammar, enforced
at append time. v1.2 only. See README.md. Stdlib only.
"""
from .form import (DISPOSITIONS, EacKvc, Refused, closure_cost, equality,
                   verify)

__all__ = ["DISPOSITIONS", "EacKvc", "Refused", "closure_cost", "equality",
           "verify"]
