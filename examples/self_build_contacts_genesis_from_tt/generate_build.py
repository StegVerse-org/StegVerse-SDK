#!/usr/bin/env python3
"""Generate the fixture KV build for the contacts genesis proof.

The build phase only. One KV build, one genesis: the trunk chain opens
with the genesis receipt, which carries the shipped-capability
register (digest-pinned to the governing table) — the build ships with
BUSINESS_CONTACTS and INVOICING as governing elements. The ASSISTANT
branch is born with the build under the seed rule (its chain begins
from the genesis digest; a bifurcation receipt on the trunk binds it).
No capability is born in the build phase: the close of the build shows
no capability genesis in any chain — shipping is not birth.

Chain grammar (the ecosystem hash rule): entry = {seq, prev, hash,
payload}; hash = sha256 over canonical JSON of {seq, prev, payload}
(sorted keys, separators (',',':'), ensure_ascii=False); the trunk's
first prev = GENESIS; a branch's first prev = the genesis digest.
Deterministic: fixed timestamps, no randomness, no wall clock.
Standard library only."""
import json, hashlib, os
HERE = os.path.dirname(os.path.abspath(__file__))
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')

TABLE = json.load(open(os.path.join(HERE, 'capability_table_gen01.json')))
REGISTER_DIGEST = hashlib.sha256(canon(TABLE['shipped_capabilities'])).hexdigest()

GENESIS_PAYLOAD = {"kind": "genesis", "kv_id": TABLE['kv_id'],
                   "build": "fixture KV build GEN 01",
                   "seed": "fixture-kv/genesis/gen01",
                   "holder": "Vale Consulting",
                   "owner": TABLE['owner'],
                   "table_digest": TABLE['table_digest'],
                   "shipped_register_digest": REGISTER_DIGEST,
                   "shipped_capabilities": [c['id'] for c in TABLE['shipped_capabilities']],
                   "ts": "2026-12-05T08:00:00Z"}

def entry_hash(seq, prev, payload):
    return hashlib.sha256(canon({"seq": seq, "prev": prev, "payload": payload})).hexdigest()

def build_chain(payloads, first_prev):
    chain = []
    for p in payloads:
        seq = len(chain) + 1
        prev = chain[-1]["hash"] if chain else first_prev
        chain.append({"seq": seq, "prev": prev, "hash": entry_hash(seq, prev, p), "payload": p})
    return chain

def branch_identity(genesis_digest, role):
    return hashlib.sha256((genesis_digest + '|' + role).encode('utf-8')).hexdigest()

def assistant_birth_payload(genesis_digest):
    return {"kind": "assistant_act", "act_kind": "birth",
            "identity_binding": branch_identity(genesis_digest, "ASSISTANT"),
            "derived_from": "genesis digest | branch role",
            "ts": "2026-12-05T08:02:00Z"}

def build():
    """The build phase. Returns (kv_chain, assistant_chain, kv_genesis_digest).
    At the close of the build, no capability genesis stands anywhere."""
    genesis_hash = entry_hash(1, "GENESIS", GENESIS_PAYLOAD)
    assistant = build_chain([assistant_birth_payload(genesis_hash)], genesis_hash)
    trunk_payloads = [
        GENESIS_PAYLOAD,
        {"kind": "bifurcation", "branch": "ASSISTANT", "genesis": genesis_hash,
         "branch_root": assistant[0]["hash"],
         "branch_identity": branch_identity(genesis_hash, "ASSISTANT"),
         "ts": "2026-12-05T08:01:00Z"},
        {"kind": "build_close", "shipped_capabilities": [c['id'] for c in TABLE['shipped_capabilities']],
         "capability_geneses": [],
         "note": "installation installs the build, not the births: both shipped capabilities stand unborn",
         "ts": "2026-12-05T08:03:00Z"},
    ]
    kv = build_chain(trunk_payloads, "GENESIS")
    assert kv[0]["hash"] == genesis_hash
    return kv, assistant, genesis_hash

def write_chain(name, chain, directory='crossings'):
    out = os.path.join(HERE, directory, name)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w') as f:
        for e in chain: f.write(canon(e).decode('utf-8') + "\n")
    return out

def main():
    kv, assistant, genesis_hash = build()
    for name, chain in [('kv_chain.jsonl', kv), ('assistant_chain.jsonl', assistant)]:
        out = write_chain(name, chain)
        print(f"wrote {out}: {len(chain)} entries, head {chain[-1]['hash']}")
    print(f"kv genesis digest {genesis_hash}")
    print("build close: no capability genesis in any chain (shipping is not birth)")

if __name__ == '__main__':
    main()
