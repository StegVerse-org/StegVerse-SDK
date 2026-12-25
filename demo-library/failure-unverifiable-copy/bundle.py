"""Failure specimen F-36: the copy that cannot carry the check.

A published verification copy promises that everything the
check consumes stands inside the copy. The specimen of record
is assessment round 3, finding R3-09: the published recheck
folder carried the two anchor chain exports, so the chains
recomputed offline, but the rail exports the verifier also
consumes existed only on the live rail faces - so the copy
could not support the full offline verification it invited.
The item stands noted-not-cured; this specimen demonstrates
the detection and the complete-bundle form the standing
remediation takes.

The verifier here is deliberately strict about its boundary:

- verify_bundle(bundle_dir, required_inputs) reads ONLY
  inside bundle_dir. There is no fallback to the working
  directory, no fetch, no live surface.
- If any required input is absent, it returns a REFUSAL
  naming exactly the missing inputs, and no verdict. A
  refusal is not a failed verdict: the check did not run.
- If every required input is present, it replays each toy
  chain and returns a verdict: MATCH when every chain folds
  to its stated head, MISMATCH naming the first chain that
  does not.

Toy chain format: JSONL, one entry per line,
{"seq": n, "prev": hash, "payload": text, "hash": hash},
where hash is the SHA-256 of prev, a newline, and the
canonical JSON of the entry without its hash field. The
genesis entry's prev is 64 zero characters.
"""
import hashlib
import json
import os

GENESIS = "0" * 64

# The six inputs the miniature verifier's manifest names:
# two chain exports and four rail exports.
REQUIRED_INPUTS = [
    "anchor-chain.jsonl",
    "dcac-chain.jsonl",
    "rail-ethereum.jsonl",
    "rail-polygon.jsonl",
    "rail-arbitrum.jsonl",
    "rail-bsc.jsonl",
]


def _entry_hash(seq, prev, payload):
    body = json.dumps({"seq": seq, "prev": prev, "payload": payload},
                      sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False)
    return hashlib.sha256((prev + "\n" + body).encode("utf-8")).hexdigest()


def write_chain(path, payloads):
    """Build a valid toy chain file at path from payload texts.
    Used to construct bundle fixtures; returns the head hash."""
    prev = GENESIS
    with open(path, "w", encoding="utf-8") as f:
        for i, payload in enumerate(payloads, start=1):
            h = _entry_hash(i, prev, payload)
            f.write(json.dumps({"seq": i, "prev": prev,
                                "payload": payload, "hash": h},
                               sort_keys=True, separators=(",", ":"),
                               ensure_ascii=False) + "\n")
            prev = h
    return prev


def replay_chain(path):
    """Fold one toy chain file. Returns its head hash.
    Raises ValueError at the first entry whose stored hash or
    prev-link does not recompute."""
    prev = GENESIS
    head = None
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            e = json.loads(line)
            if e["prev"] != prev:
                raise ValueError("prev-link break at seq %s" % e["seq"])
            if e["hash"] != _entry_hash(e["seq"], e["prev"], e["payload"]):
                raise ValueError("hash mismatch at seq %s" % e["seq"])
            prev = e["hash"]
            head = e["hash"]
    if head is None:
        raise ValueError("empty chain")
    return head


def verify_bundle(bundle_dir, required_inputs=REQUIRED_INPUTS):
    """Run the check from the bundle alone.

    Returns a refusal {"refused": True, "verdict": None,
    "missing": [...]} naming exactly the required inputs the
    bundle does not carry - and no verdict - or a verdict
    {"refused": False, "verdict": "MATCH"|"MISMATCH",
    "heads": {name: head}, "failed_input": name|None}.
    Reads only inside bundle_dir.
    """
    missing = [name for name in required_inputs
               if not os.path.isfile(os.path.join(bundle_dir, name))]
    if missing:
        return {"refused": True, "verdict": None, "missing": missing}
    heads = {}
    for name in required_inputs:
        try:
            heads[name] = replay_chain(os.path.join(bundle_dir, name))
        except (ValueError, KeyError, json.JSONDecodeError) as exc:
            return {"refused": False, "verdict": "MISMATCH",
                    "heads": heads, "failed_input": name,
                    "reason": str(exc)}
    return {"refused": False, "verdict": "MATCH",
            "heads": heads, "failed_input": None}
