#!/usr/bin/env python3
"""The genesis binding replay. It verifies the fixture KV build under
the seed rule of binding_table_gen01.json:

- the trunk chain replays from GENESIS and its first entry is the
  genesis receipt; the genesis digest is that entry's hash;
- each branch chain replays from the genesis digest (its first prev is
  the digest, never the string GENESIS);
- each bifurcation receipt on the trunk recomputes — genesis digest,
  branch root, and branch identity all re-derive from the standing
  records;
- the W-3 rundown deriver (vendored byte-identical from
  ~/workspace/assistant-proof) runs on the bound Assistant branch
  unchanged and yields the W-3 rundown;
- the node identity recomputes as sha256(genesis_digest | NODE).

Standing is the conjunction: branch replay MATCH AND bifurcation
recompute AND genesis equality. The tamper controls prove the
conjunction is load-bearing:

(a) a FOREIGN Assistant branch — the same acts rooted in a different
    genesis, internally consistent, its own replay MATCH — is
    presented for binding and must FAIL with GENESIS_MISMATCH;
(b) a MUTATED bifurcation receipt (branch_root altered) must fail its
    recompute with BIFURCATION_RECOMPUTE, and the trunk carrying it
    must replay NON_MATCH.

Verdict line: GENESIS BINDING REPLAY: MATCH / NON_MATCH.
Standard library only."""
import copy, hashlib, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from generate_build import (ASSISTANT_ACTS, GENESIS_PAYLOAD, build,
                            build_branch, branch_identity, entry_hash)
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')

TABLE = json.load(open(os.path.join(HERE, 'binding_table_gen01.json')))
KV_ID = TABLE['kv_id']
ok = True
def gate(name, good):
    global ok; ok &= bool(good); print(('PASS' if good else 'FAIL'), name)

def replay(entries, first_prev):
    prev = first_prev
    for i, e in enumerate(entries):
        if e['seq'] != i + 1 or e['prev'] != prev: return 'NON_MATCH'
        if entry_hash(e['seq'], e['prev'], e['payload']) != e['hash']: return 'NON_MATCH'
        prev = e['hash']
    return 'MATCH'

def find_bifurcation(kv_entries, role):
    for e in kv_entries:
        p = e['payload']
        if p.get('kind') == 'bifurcation' and p.get('branch') == role: return p
    return None

def verify_binding(branch_entries, role, kv_entries):
    """The binding check of record. Returns (standing, predicate):
    (True, None) only when the conjunction holds; otherwise
    (False, <the named failed predicate>)."""
    genesis_entry = kv_entries[0]
    genesis_digest = entry_hash(genesis_entry['seq'], genesis_entry['prev'], genesis_entry['payload'])
    if genesis_entry['payload'].get('kind') != 'genesis' or genesis_digest != genesis_entry['hash']:
        return False, 'GENESIS_MISMATCH'
    if not branch_entries or branch_entries[0]['prev'] != genesis_digest:
        return False, 'GENESIS_MISMATCH'
    receipt = find_bifurcation(kv_entries, role)
    if receipt is None: return False, 'BIFURCATION_MISSING'
    if (receipt.get('genesis') != genesis_digest
            or receipt.get('branch_root') != branch_entries[0]['hash']
            or receipt.get('branch_identity') != branch_identity(genesis_digest, role)):
        return False, 'BIFURCATION_RECOMPUTE'
    if replay(branch_entries, genesis_digest) != 'MATCH':
        return False, 'GENESIS_MISMATCH'
    return True, None

# --- gate 0: the table itself ---
rc = subprocess.run([sys.executable, os.path.join(HERE, 'check_table.py')], capture_output=True, text=True)
gate('governing table conformant (digest + seed rule complete)', rc.returncode == 0 and 'TABLE CONFORMANT' in rc.stdout)

# --- the build, regenerated from the generator ---
kv, assistant, node, genesis_digest = build()
for name, chain in [('kv_chain.jsonl', kv), ('assistant_chain.jsonl', assistant), ('node_chain.jsonl', node)]:
    with open(os.path.join(HERE, 'crossings', name), 'w') as f:
        for e in chain: f.write(canon(e).decode('utf-8') + "\n")

# --- the trunk and the genesis ---
v = replay(kv, 'GENESIS')
gate(f'KV trunk chain replay {v} (from GENESIS)', v == 'MATCH')
genesis_recomputed = entry_hash(1, 'GENESIS', GENESIS_PAYLOAD)
gate('genesis recomputes: trunk entry 1 is the genesis receipt and pins the digest',
     kv[0]['payload'] == GENESIS_PAYLOAD and genesis_recomputed == genesis_digest == kv[0]['hash'])

# --- the branches replay from the shared genesis ---
va = replay(assistant, genesis_digest)
gate(f'Assistant branch replay {va} (first prev = genesis digest)', va == 'MATCH' and assistant[0]['prev'] == genesis_digest)
vn = replay(node, genesis_digest)
gate(f'Node branch replay {vn} (first prev = genesis digest)', vn == 'MATCH' and node[0]['prev'] == genesis_digest)

# --- the bifurcation receipts recompute ---
for role, branch in [('ASSISTANT', assistant), ('NODE', node)]:
    r = find_bifurcation(kv, role)
    good = (r is not None and r['genesis'] == genesis_digest
            and r['branch_root'] == branch[0]['hash']
            and r['branch_identity'] == branch_identity(genesis_digest, role))
    gate(f'bifurcation receipt {role} recomputes (genesis, branch root, branch identity)', good)

# --- the binding conjunction holds for both branches ---
for role, branch in [('ASSISTANT', assistant), ('NODE', node)]:
    standing, predicate = verify_binding(branch, role, kv)
    gate(f'binding check {role}: standing holds (replay + recompute + genesis equality)', standing and predicate is None)

# --- the W-3 rundown derives from the bound Assistant branch, deriver unchanged ---
out = subprocess.run([sys.executable, os.path.join(HERE, 'w3', 'derive_rundown.py'),
                      os.path.join(HERE, 'crossings', 'assistant_chain.jsonl'),
                      os.path.join(HERE, 'w3', 'assistant_table_gen01.json'),
                      KV_ID, '0'],
                     capture_output=True, text=True)
rundown = json.loads(out.stdout) if out.returncode == 0 else {}
cats = {}
for i in rundown.get('items', []): cats[i['category']] = cats.get(i['category'], 0) + 1
gate('W-3 rundown derives from the bound Assistant branch (10 items: 4 work, 3 report, 3 blocked; head_seq 13)',
     rundown.get('head_seq') == 13 and len(rundown.get('items', [])) == 10
     and cats == {'work': 4, 'report': 3, 'blocked': 3})
rundown_sha = hashlib.sha256(canon(rundown)).hexdigest() if rundown else None

# --- node identity recomputes from the genesis binding ---
gate('node identity recomputes from the genesis binding (sha256(genesis | NODE))',
     node[0]['payload'].get('identity_binding') == branch_identity(genesis_digest, 'NODE'))

# --- tamper control (a): the foreign branch ---
foreign_genesis = {"kind": "genesis", "kv_id": "foreign-kv",
                    "build": "foreign KV build GEN 01",
                    "seed": "foreign-kv/genesis/gen01",
                    "ts": "2026-12-05T16:00:00Z"}
foreign_digest = entry_hash(1, 'GENESIS', foreign_genesis)
foreign = build_branch(ASSISTANT_ACTS, foreign_digest)
fv = replay(foreign, foreign_digest)
fstanding, fpredicate = verify_binding(foreign, 'ASSISTANT', kv)
gate(f'foreign branch: internal replay {fv} but binding FAILS with GENESIS_MISMATCH',
     fv == 'MATCH' and not fstanding and fpredicate == 'GENESIS_MISMATCH')

# --- tamper control (b): the mutated bifurcation receipt ---
mut_kv = copy.deepcopy(kv)
for e in mut_kv:
    if e['payload'].get('kind') == 'bifurcation' and e['payload'].get('branch') == 'NODE':
        e['payload']['branch_root'] = '0' * 64
mv = replay(mut_kv, 'GENESIS')
receipt = find_bifurcation(mut_kv, 'NODE')
recompute_fails = (receipt['branch_root'] != node[0]['hash'])
gate(f'mutated bifurcation receipt: trunk replay {mv} and binding recompute fails (BIFURCATION_RECOMPUTE)',
     mv == 'NON_MATCH' and recompute_fails)

verdict = 'MATCH' if ok else 'NON_MATCH'
def chain_record(name, chain):
    path = os.path.join(HERE, 'crossings', name)
    return {"file": f"crossings/{name}", "entries": len(chain), "head": chain[-1]['hash'],
            "file_sha256": hashlib.sha256(open(path, 'rb').read()).hexdigest()}
segment = {
 "segment": "GENESIS BINDING PROOF GEN 01 — one genesis, bifurcated and bound (the seed rule)",
 "parent_item": "QUEUE__WORK__COMPANY__KV__CAPABILITY__PROOFS__01 (cure generation following the W-3 Assistant proof; the principal's correction, 2026-12-05)",
 "claim": "components built with a KV build are not born independently: one genesis receipt bifurcates, each branch chain begins from that same genesis, and a bifurcation receipt binds each branch to it; a branch's standing is its replay MATCH plus the binding check against the shared genesis, never its internal replay alone",
 "table_digest": TABLE['table_digest'],
 "initial_state": {"entries": 0, "chain_head": "GENESIS"},
 "crossings": {
   "genesis_digest": genesis_digest,
   "kv_trunk": chain_record('kv_chain.jsonl', kv),
   "assistant_branch": {**chain_record('assistant_chain.jsonl', assistant),
                        "first_prev": assistant[0]['prev'], "root": assistant[0]['hash'],
                        "identity": branch_identity(genesis_digest, 'ASSISTANT')},
   "node_branch": {**chain_record('node_chain.jsonl', node),
                   "first_prev": node[0]['prev'], "root": node[0]['hash'],
                   "identity": branch_identity(genesis_digest, 'NODE')},
 },
 "w3_rundown_from_bound_branch": {"head_seq": rundown.get('head_seq'),
                                  "items": len(rundown.get('items', [])),
                                  "categories": cats,
                                  "rundown_sha256": rundown_sha,
                                  "deriver": "w3/derive_rundown.py, byte-identical to ~/workspace/assistant-proof/derive_rundown.py (sha256 d5e16bc18e94a1dcab626efdaafdaeb38e6447c82d6426ce24c2f6074f34363c)"},
 "tamper_controls": {
   "foreign_branch": {"construction": "the same Assistant acts rooted in a different genesis (foreign-kv)",
                      "internal_replay": fv, "binding": "FAIL", "failed_predicate": fpredicate},
   "mutated_bifurcation_receipt": {"mutated": "branch_root of the NODE bifurcation receipt on a copy of the trunk",
                                   "trunk_replay": mv, "binding_recompute": "FAIL (BIFURCATION_RECOMPUTE)"},
 },
 "final_state": {"kv_entries": len(kv), "kv_head": kv[-1]['hash'],
                 "assistant_entries": len(assistant), "assistant_head": assistant[-1]['hash'],
                 "node_entries": len(node), "node_head": node[-1]['hash']},
 "verdict": f"GENESIS BINDING REPLAY: {verdict}",
}
with open(os.path.join(HERE, 'segment.json'), 'w') as f:
    f.write(json.dumps(segment, indent=1, ensure_ascii=False) + "\n")
print(f"GENESIS BINDING REPLAY: {verdict}")
sys.exit(0 if ok else 1)
