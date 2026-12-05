#!/usr/bin/env python3
"""Generate the fixture Assistant act chain for the W-3 stage proof.

The act script is fixed data (deterministic timestamps, no randomness, no
wall clock): reproducibility is a byte property. The script exercises every
act class and every derivation rule of the governing table: member-side
receipts and non-receipt entries (never selected), assistant work receipts,
eos_query reports, both blocked rules (act_kind *_refused and
refs.result = refused), and a receipt with no summary (headline falls back
to act_kind). Tranche 2 is the growth tranche: appended after the full-chain
checkpoint to prove the rundown tracks the chain as it grows.

Chain grammar (the ecosystem hash rule): entry = {seq, prev, hash, payload};
hash = sha256 over canonical JSON of {seq, prev, payload} (sorted keys,
separators (',',':'), ensure_ascii=False); first prev = GENESIS.
Standard library only."""
import json, hashlib, os
HERE = os.path.dirname(os.path.abspath(__file__))
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')

def R(side, act_id, act_kind, ts, summary=None, refs=None):
    p = {"kind": "receipt", "side": side, "act_id": act_id, "act_kind": act_kind, "ts": ts}
    if summary is not None: p["summary"] = summary
    p["refs"] = refs or {}
    return p

TRANCHE_1 = [
 R("member",    "ORD-1", "order",        "2026-12-05T14:00:00Z", "Member placed order ORD-1"),
 R("assistant", "ORD-1", "order",        "2026-12-05T14:01:00Z", "Order ORD-1 completed: fixture assembled"),
 {"kind": "ingress", "side": "member", "act_id": "NOTE-0", "act_kind": "note", "ts": "2026-12-05T14:02:00Z", "summary": "Ingress note, not a receipt", "refs": {}},
 R("assistant", "Q-1",   "eos_query",    "2026-12-05T14:03:00Z", "Answered: what stands in this KV"),
 R("assistant", "EXP-1", "export_refused", "2026-12-05T14:04:00Z", "Export refused: scope not held"),
 R("assistant", "SHR-1", "share",        "2026-12-05T14:05:00Z", "Share not performed", {"result": "refused"}),
 R("member",    "Q-2",   "eos_query",    "2026-12-05T14:06:00Z", "Member asked Q-2"),
 R("assistant", "FIL-1", "filing",       "2026-12-05T14:07:00Z"),
 R("assistant", "NOTE-1", "note",        "2026-12-05T14:08:00Z", "Noted the member's preference"),
 R("assistant", "Q-3",   "eos_query",    "2026-12-05T14:09:00Z", "Answered: the standing of the fixture"),
]
TRANCHE_2 = [
 R("assistant", "ORD-2", "order",          "2026-12-05T14:10:00Z", "Order ORD-2 completed: growth tranche"),
 R("assistant", "PAY-1", "payment_refused", "2026-12-05T14:11:00Z", "Payment refused: rail not bound"),
 R("assistant", "Q-4",   "eos_query",      "2026-12-05T14:12:00Z", "Answered: what changed since"),
]
ACT_SCRIPT = TRANCHE_1 + TRANCHE_2

def append_entry(chain, payload):
    seq = len(chain) + 1
    prev = chain[-1]["hash"] if chain else "GENESIS"
    h = hashlib.sha256(canon({"seq": seq, "prev": prev, "payload": payload})).hexdigest()
    return {"seq": seq, "prev": prev, "hash": h, "payload": payload}

def build_chain(payloads):
    chain = []
    for p in payloads: chain.append(append_entry(chain, p))
    return chain

def main():
    chain = build_chain(ACT_SCRIPT)
    out = os.path.join(HERE, 'crossings', 'assistant_chain.jsonl')
    with open(out, 'w') as f:
        for e in chain: f.write(canon(e).decode('utf-8') + "\n")
    print(f"wrote {out}: {len(chain)} entries, head {chain[-1]['hash']}")

if __name__ == '__main__':
    main()
