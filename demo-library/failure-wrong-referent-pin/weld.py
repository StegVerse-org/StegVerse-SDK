"""Failure specimen F-32: the pin that binds the wrong object.

A genesis weld names a chain and pins a hash claimed to be
that chain's genesis hash - the hash of its first entry. The
historical specimen (anchor chain entries 296-300, twins DCAC
5-9) pinned the genesis terminals of the rails harness
service chain - real hashes of a real chain - as if they were
the genesis hashes of the chains the welds named. Every form
check passed; the referent was wrong. The correction stands
at anchor chain 331 (twin DCAC 35), cure round 2 finding
R2-04.

The chain construction is the one StegLearn teaches: each
entry's hash is the SHA-256 of the previous entry's hash, a
newline, and the entry's text; the first entry's previous
hash is 64 zeros.

This module carries the three acts of the lesson:

- form_ok(value): the F-02 form predicate. It passes on the
  defective weld's pin exactly as it passes on a sound one -
  form cannot catch this class, and the tests prove it.
- make_weld(name, pinned): a weld entry, naming a chain and
  pinning a value claimed as its genesis hash.
- verify_weld(weld, named_chain): the detection. Recompute
  the named chain's genesis hash and terminal from its own
  entries and compare the pin against them. The pin is true
  only if it equals the named chain's genesis hash; the
  result names both hashes either way, so a reader can see
  what was pinned and what the named chain actually starts
  from.
"""
import hashlib
import re

GENESIS_PREV = "0" * 64
FORM = re.compile(r"^[0-9a-f]{64}$")

# The miniature chains of the lesson exhibit. NAMED is the
# chain the weld names; HARNESS is the chain whose terminal
# the defective weld pinned under NAMED's name.
NAMED_TEXTS = [
    "rail-a genesis: the rail chain opens and receipts its "
    "first crossing",
    "rail-a entry 2: the first receipt-rung crossing settles",
]
HARNESS_TEXTS = [
    "harness genesis: the rails harness service chain opens",
    "harness entry 2: the harness records the rail state at "
    "its terminal",
]


def entry_hash(prev, text):
    return hashlib.sha256(
        (prev + "\n" + text).encode("utf-8")).hexdigest()


def build_chain(texts):
    """The chain's entry hashes, in order, from the genesis
    link of 64 zeros."""
    hashes = []
    prev = GENESIS_PREV
    for text in texts:
        h = entry_hash(prev, text)
        hashes.append(h)
        prev = h
    return hashes


def genesis_hash(chain):
    return chain[0]


def terminal_hash(chain):
    return chain[-1]


def form_ok(value):
    """True iff value is exactly 64 lowercase hex characters.
    A form predicate only: it says nothing about what the
    value names."""
    return isinstance(value, str) and bool(FORM.match(value))


def make_weld(chain_name, pinned):
    return {"chain": chain_name, "claims": "genesis hash",
            "pinned": pinned}


def verify_weld(weld, named_chain):
    """Recompute the named chain's genesis hash and terminal
    and compare the weld's pin against them. ok iff the pin
    equals the named chain's genesis hash - the value the
    weld claims to pin. The reason names the pinned value
    and the named chain's true genesis hash in every case."""
    genesis = genesis_hash(named_chain)
    terminal = terminal_hash(named_chain)
    pinned = weld["pinned"]
    if pinned == genesis:
        return {"ok": True, "pinned": pinned,
                "genesis": genesis, "terminal": terminal,
                "reason": "pin %s equals the genesis hash %s "
                          "of the chain it names"
                          % (pinned, genesis)}
    if pinned == terminal:
        return {"ok": False, "pinned": pinned,
                "genesis": genesis, "terminal": terminal,
                "reason": "pin %s is the terminal of the named "
                          "chain, not its genesis hash %s"
                          % (pinned, genesis)}
    return {"ok": False, "pinned": pinned,
            "genesis": genesis, "terminal": terminal,
            "reason": "pin %s does not equal the genesis hash "
                      "%s of the chain it names"
                      % (pinned, genesis)}
