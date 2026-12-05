#!/usr/bin/env python3
"""Generate the fixture KV build for the genesis binding proof.

One build, one genesis. The KV trunk chain opens with the genesis
receipt; the ASSISTANT and NODE branch chains each begin with first
prev = the genesis digest (never the string GENESIS); bifurcation
receipts on the trunk bind each branch — {genesis digest, branch role,
branch root} — and each branch's identity is derived as
sha256(genesis_digest | branch_role), echoing the StegNode production
identity cure (identity_binding = sha256(table_digest | birth act)) with
the genesis as the birth act.

The Assistant branch acts are the W-3 fixture act script verbatim
(~/workspace/assistant-proof/generate_chain.py), so the W-3 rundown
deriver runs on the bound branch unchanged. The act script is fixed
data: deterministic timestamps, no randomness, no wall clock —
reproducibility is a byte property.

Chain grammar (the ecosystem hash rule): entry = {seq, prev, hash,
payload}; hash = sha256 over canonical JSON of {seq, prev, payload}
(sorted keys, separators (',',':'), ensure_ascii=False); the trunk's
first prev = GENESIS; a branch's first prev = the genesis digest.
Standard library only."""
import json, hashlib, os
HERE = os.path.dirname(os.path.abspath(__file__))
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')

GENESIS_PAYLOAD = {"kind": "genesis", "kv_id": "fixture-kv",
                   "build": "fixture KV build GEN 01",
                   "seed": "fixture-kv/genesis/gen01",
                   "ts": "2026-12-05T15:00:00Z"}

def R(side, act_id, act_kind, ts, summary=None, refs=None):
    p = {"kind": "receipt", "side": side, "act_id": act_id, "act_kind": act_kind, "ts": ts}
    if summary is not None: p["summary"] = summary
    p["refs"] = refs or {}
    return p

# The W-3 fixture act script, verbatim (assistant-proof/generate_chain.py).
ASSISTANT_ACTS = [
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
 R("assistant", "ORD-2", "order",          "2026-12-05T14:10:00Z", "Order ORD-2 completed: growth tranche"),
 R("assistant", "PAY-1", "payment_refused", "2026-12-05T14:11:00Z", "Payment refused: rail not bound"),
 R("assistant", "Q-4",   "eos_query",      "2026-12-05T14:12:00Z", "Answered: what changed since"),
]

KV_ACTS = [
 {"kind": "kv_act", "act": "member_install", "detail": "member KV recognized and installed from the build", "ts": "2026-12-05T15:03:00Z"},
 {"kind": "kv_act", "act": "record", "detail": "coordination request recorded on the trunk", "ts": "2026-12-05T15:04:00Z"},
 {"kind": "kv_act", "act": "standing_read", "detail": "standing derived at query time from the trunk alone", "ts": "2026-12-05T15:05:00Z"},
]

def node_acts(identity):
    return [
     {"kind": "node_act", "act_kind": "birth", "identity_binding": identity,
      "derived_from": "genesis digest | branch role", "ts": "2026-12-05T15:02:00Z"},
     {"kind": "node_act", "act_kind": "ingress", "detail": "ingress is unconditional", "ts": "2026-12-05T15:06:00Z"},
     {"kind": "node_act", "act_kind": "standing", "detail": "standing asserted by replay", "ts": "2026-12-05T15:07:00Z"},
    ]

def entry_hash(seq, prev, payload):
    return hashlib.sha256(canon({"seq": seq, "prev": prev, "payload": payload})).hexdigest()

def build_branch(payloads, first_prev):
    chain = []
    for p in payloads:
        seq = len(chain) + 1
        prev = chain[-1]["hash"] if chain else first_prev
        chain.append({"seq": seq, "prev": prev, "hash": entry_hash(seq, prev, p), "payload": p})
    return chain

def branch_identity(genesis_digest, role):
    return hashlib.sha256((genesis_digest + '|' + role).encode('utf-8')).hexdigest()

def build():
    """Returns (kv_chain, assistant_chain, node_chain, genesis_digest)."""
    genesis_hash = entry_hash(1, "GENESIS", GENESIS_PAYLOAD)
    assistant = build_branch(ASSISTANT_ACTS, genesis_hash)
    node = build_branch(node_acts(branch_identity(genesis_hash, "NODE")), genesis_hash)
    trunk_payloads = [
        GENESIS_PAYLOAD,
        {"kind": "bifurcation", "branch": "ASSISTANT", "genesis": genesis_hash,
         "branch_root": assistant[0]["hash"],
         "branch_identity": branch_identity(genesis_hash, "ASSISTANT"),
         "ts": "2026-12-05T15:01:00Z"},
        {"kind": "bifurcation", "branch": "NODE", "genesis": genesis_hash,
         "branch_root": node[0]["hash"],
         "branch_identity": branch_identity(genesis_hash, "NODE"),
         "ts": "2026-12-05T15:01:30Z"},
    ] + KV_ACTS
    kv = build_branch(trunk_payloads, "GENESIS")
    assert kv[0]["hash"] == genesis_hash
    return kv, assistant, node, genesis_hash

def write_chain(name, chain):
    out = os.path.join(HERE, 'crossings', name)
    with open(out, 'w') as f:
        for e in chain: f.write(canon(e).decode('utf-8') + "\n")
    return out

def main():
    kv, assistant, node, genesis_hash = build()
    for name, chain in [('kv_chain.jsonl', kv), ('assistant_chain.jsonl', assistant), ('node_chain.jsonl', node)]:
        out = write_chain(name, chain)
        print(f"wrote {out}: {len(chain)} entries, head {chain[-1]['hash']}")
    print(f"genesis digest {genesis_hash}")

if __name__ == '__main__':
    main()
