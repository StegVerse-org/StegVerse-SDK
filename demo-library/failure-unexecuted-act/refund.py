"""Failure specimen F-35: the act recorded but not executed.

On the 4LPH4 (Tron) rail, the refund at chain sequence 66 -
refunding pair 4LPH4-CROSSING-0007, 15,000 base units of USDT
(asset TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t) - stood recorded on
the chain while the on-chain return of the funds had not
happened. The chain replayed to MATCH, because replay
recomputes the record against itself; the divergence lived
between the record and the world. Cure round 2 executed the
return on-chain (block 89,141,403) and only then closed the
rail at its executed head (74 entries; AC 344 / DCAC 48).

This module carries the lesson's two accounts:

- RecordChain: the record - a hash-chained list of entries.
  record_refund() appends the refund entry and nothing else:
  the record now claims the return.
- World: the world the claim names - balances and executed
  transactions on the external chain. execute_return() is
  the only act that moves it.

And the two reader acts of the lesson:

- divergence_check(record, world): for every refund the
  record claims, look in the world for the return - a
  transaction moving the amount of the asset to the payer.
  Each claim the world does not confirm is returned as a
  divergence naming the pair and the amount.
- confirmed_head(record, world): the head a close may
  certify. While any divergence stands, the world confirms
  no head (None) and close_head(record) - the head computed
  over the record alone - is not the confirmed head. After
  execution the two agree.
"""
import hashlib
import json

GENESIS = "0" * 64

ASSET_USDT = "TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t"
SPECIMEN_PAIR = "4LPH4-CROSSING-0007"
SPECIMEN_AMOUNT = 15000
SPECIMEN_BLOCK = 89141403

RAIL = "rail-holding"


def _canonical(entry):
    return json.dumps(entry, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False)


class RecordChain:
    """The record: entries hash-chained in the construction
    the lessons teach (each hash is the SHA-256 of the
    previous hash, a newline, and the entry's canonical
    line). Replay verifies this chain against itself - and
    nothing outside it."""

    def __init__(self):
        self.entries = []

    def append(self, body):
        prev = self.entries[-1]["hash"] if self.entries else GENESIS
        entry = {"seq": len(self.entries) + 1, "body": body,
                 "prev": prev}
        entry["hash"] = hashlib.sha256(
            (prev + "\n" + _canonical(entry)).encode("utf-8")
        ).hexdigest()
        self.entries.append(entry)
        return entry

    def replay_ok(self):
        prev = GENESIS
        for i, e in enumerate(self.entries):
            if e["seq"] != i + 1 or e["prev"] != prev:
                return False
            body = {"seq": e["seq"], "body": e["body"], "prev": e["prev"]}
            if hashlib.sha256(
                    (prev + "\n" + _canonical(body)).encode("utf-8")
            ).hexdigest() != e["hash"]:
                return False
            prev = e["hash"]
        return True

    def refunds(self):
        return [e for e in self.entries
                if e["body"].get("kind") == "REFUND"]


class World:
    """The external chain, in miniature: balances keyed by
    (account, asset) and the transactions actually executed.
    A balance lookup and a transaction lookup are the two
    observations the lesson's detection runs."""

    def __init__(self, balances=None):
        self.balances = dict(balances or {})
        self.transactions = []

    def balance(self, account, asset):
        return self.balances.get((account, asset), 0)

    def returns_for(self, pair_id):
        return [t for t in self.transactions
                if t["kind"] == "RETURN" and t["pair_id"] == pair_id]


def record_refund(record, pair_id, payer, amount, asset):
    """Append the refund to the record. This is the whole of
    the historical act at seq 66: the record claims the
    return; the world is not touched."""
    return record.append({
        "kind": "REFUND",
        "pair_id": pair_id,
        "payer": payer,
        "amount": amount,
        "asset": asset,
        "claim": "funds returned to the payer",
    })


def execute_return(record, world, seq, block):
    """Execute the recorded refund in the world: move the
    amount of the asset from the rail's holding to the payer
    and append the return transaction. Refuses a seq that
    names no recorded refund, and a refund already executed."""
    entry = next((e for e in record.entries if e["seq"] == seq), None)
    if entry is None or entry["body"].get("kind") != "REFUND":
        raise ValueError("seq %r names no recorded refund" % (seq,))
    body = entry["body"]
    if world.returns_for(body["pair_id"]):
        raise ValueError("refund of %s already executed"
                         % body["pair_id"])
    asset, amount, payer = body["asset"], body["amount"], body["payer"]
    if world.balance(RAIL, asset) < amount:
        raise ValueError("rail holding cannot cover the return")
    world.balances[(RAIL, asset)] = world.balance(RAIL, asset) - amount
    world.balances[(payer, asset)] = world.balance(payer, asset) + amount
    tx = {"kind": "RETURN", "pair_id": body["pair_id"],
          "from": RAIL, "to": payer, "amount": amount,
          "asset": asset, "block": block, "executes_seq": seq}
    world.transactions.append(tx)
    return tx


def divergence_check(record, world):
    """The detection, reader-side: for every refund the
    record claims, the world must show a return transaction
    of the same amount and asset to the payer. Each
    unconfirmed claim is a divergence naming pair and
    amount."""
    out = []
    for e in record.refunds():
        b = e["body"]
        confirmed = any(
            t["amount"] == b["amount"] and t["asset"] == b["asset"]
            and t["to"] == b["payer"]
            for t in world.returns_for(b["pair_id"]))
        if not confirmed:
            out.append(
                "seq %d: refund of %s (%d base units of %s) is "
                "recorded but not executed: no return transaction "
                "in the world" % (e["seq"], b["pair_id"],
                                   b["amount"], b["asset"]))
    return out


def close_head(record):
    """The head computed over the record alone - what a close
    taken before checking the world would certify."""
    return record.entries[-1]["hash"] if record.entries else GENESIS


def confirmed_head(record, world):
    """The head the world confirms. While any recorded refund
    stands unexecuted, the world confirms no head: None,
    which is not close_head(record). Once every claim is
    executed, the confirmed head is the record's head."""
    if divergence_check(record, world):
        return None
    return close_head(record)
