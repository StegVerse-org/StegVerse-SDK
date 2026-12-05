#!/usr/bin/env python3
"""The W-3 Assistant stage proof driver. It plays both sides from the same
acts:

SURFACE SIDE — appends the fixture acts one at a time and, at each
checkpoint, records the rundown the surface presents, computed by a fold
that mirrors the production derivation of record (kv-workspace-app run.py
_rundown, Build 34) exactly: select receipt+assistant, *_refused or
refs.result=refused -> blocked, eos_query -> report, else work; headline
summary-or-act_kind; newest first; head_seq; new_count past since_seq.

BLIND SIDE — re-derives the rundown from chain prefixes alone, in a
separate process running derive_rundown.py, which reads only the chain
file and the governing table and evaluates the rules from the table as
data. At every checkpoint the blind derivation must equal the recorded
surface rundown BYTE FOR BYTE.

TAMPER CONTROLS — one act payload in a copy of the chain is mutated: the
chain replay must report NON_MATCH and the blind re-derivation must
diverge from the recorded surface rundown.

Verdict line: ASSISTANT STAGE REPLAY: MATCH / NON_MATCH.
Standard library only."""
import copy, hashlib, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from generate_chain import ACT_SCRIPT, TRANCHE_1, append_entry
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')

TABLE = json.load(open(os.path.join(HERE, 'assistant_table_gen01.json')))
KV_ID = TABLE['kv_id']
ok = True
def gate(name, good):
    global ok; ok &= bool(good); print(('PASS' if good else 'FAIL'), name)

def replay(entries):
    prev = 'GENESIS'
    for i, e in enumerate(entries):
        if e['seq'] != i + 1 or e['prev'] != prev: return 'NON_MATCH'
        h = hashlib.sha256(canon({"seq": e['seq'], "prev": e['prev'], "payload": e['payload']})).hexdigest()
        if h != e['hash']: return 'NON_MATCH'
        prev = e['hash']
    return 'MATCH'

def surface_rundown(entries, since_seq=0):
    """The production fold, mirrored from run.py _rundown (Build 34)."""
    items = []
    for e in entries:
        p = e['payload']
        if p.get('kind') != 'receipt' or p.get('side') != 'assistant': continue
        ak = p.get('act_kind') or ''
        refs = p.get('refs') or {}
        if ak.endswith('_refused') or refs.get('result') == 'refused': category = 'blocked'
        elif ak == 'eos_query': category = 'report'
        else: category = 'work'
        items.append({"act_id": p.get('act_id'), "seq": e['seq'], "ts": p.get('ts'),
                      "act_kind": ak, "category": category,
                      "headline": p.get('summary') or ak})
    items.sort(key=lambda i: i['seq'] or 0, reverse=True)
    head_seq = items[0]['seq'] if items else 0
    new_count = sum(1 for i in items if (i['seq'] or 0) > since_seq)
    return {"kv_id": KV_ID, "items": items, "head_seq": head_seq, "new_count": new_count}

def blind_rundown(chain_path, since_seq, upto):
    out = subprocess.run([sys.executable, os.path.join(HERE, 'derive_rundown.py'),
                          chain_path, os.path.join(HERE, 'assistant_table_gen01.json'),
                          KV_ID, str(since_seq), str(upto)],
                         capture_output=True, text=True)
    if out.returncode != 0: raise RuntimeError(out.stderr)
    return out.stdout.strip().encode('utf-8')

# --- gate 0: the table itself ---
rc = subprocess.run([sys.executable, os.path.join(HERE, 'check_table.py')], capture_output=True, text=True)
gate('governing table conformant (digest + rules complete)', rc.returncode == 0 and 'TABLE CONFORMANT' in rc.stdout)

# --- surface side: append acts, record rundowns at checkpoints ---
CHECKPOINTS = [
    {"name": "genesis", "upto": 0, "since_seq": 0},
    {"name": "mid-chain", "upto": 5, "since_seq": 0},
    {"name": "full-chain", "upto": len(TRANCHE_1), "since_seq": 0},
    {"name": "after-growth", "upto": len(ACT_SCRIPT), "since_seq": len(TRANCHE_1)},
]
chain, recorded = [], {}
recorded['genesis'] = surface_rundown(chain, 0)
for p in ACT_SCRIPT:
    chain.append(append_entry(chain, p))
    for cp in CHECKPOINTS:
        if cp['upto'] == len(chain) and cp['name'] not in recorded:
            recorded[cp['name']] = surface_rundown(chain, cp['since_seq'])
gate('surface recorded rundowns at all checkpoints', len(recorded) == len(CHECKPOINTS))

chain_path = os.path.join(HERE, 'crossings', 'assistant_chain.jsonl')
with open(chain_path, 'w') as f:
    for e in chain: f.write(canon(e).decode('utf-8') + "\n")

# --- the honest chain replays ---
v = replay(chain)
gate(f'fixture chain replay {v}', v == 'MATCH')

# --- blind side: re-derive from prefixes alone, byte-compare ---
seg_checks = []
for cp in CHECKPOINTS:
    blind = blind_rundown(chain_path, cp['since_seq'], cp['upto'])
    surface = canon(recorded[cp['name']])
    same = blind == surface
    head = chain[cp['upto'] - 1]['hash'] if cp['upto'] else 'GENESIS'
    seg_checks.append({"name": cp['name'], "upto": cp['upto'], "since_seq": cp['since_seq'],
                       "chain_head": head,
                       "surface_rundown_sha256": hashlib.sha256(surface).hexdigest(),
                       "blind_rundown_sha256": hashlib.sha256(blind).hexdigest(),
                       "byte_identical": same})
    gate(f"blind derivation == surface rundown at {cp['name']} (T={cp['upto']})", same)

# --- tamper controls ---
tampered = copy.deepcopy(chain)
tampered[1]['payload']['summary'] = 'Order ORD-1 completed: TAMPERED'
tv = replay(tampered)
gate(f'tampered chain replay {tv}', tv == 'NON_MATCH')
with tempfile.NamedTemporaryFile('w', suffix='.jsonl', delete=False) as tf:
    for e in tampered: tf.write(canon(e).decode('utf-8') + "\n")
    tpath = tf.name
tblind = blind_rundown(tpath, 0, len(TRANCHE_1))
tsame = tblind == canon(recorded['full-chain'])
gate('tampered re-derivation diverges from recorded surface rundown', not tsame)
os.unlink(tpath)

verdict = 'MATCH' if ok else 'NON_MATCH'
segment = {
 "segment": "ASSISTANT STAGE PROOF GEN 01 — the rundown as a derivation (W-3)",
 "parent_item": "QUEUE__WORK__COMPANY__KV__CAPABILITY__PROOFS__01, W-3",
 "claim": "the Assistant's rundown is a derivation from its receipt chain at query time, not a stored state: recomputed from the chain alone, it equals the rundown the surface presents, at every checkpoint in the chain's growth",
 "table_digest": TABLE['table_digest'],
 "initial_state": {"entries": 0, "chain_head": "GENESIS"},
 "checkpoints": seg_checks,
 "tamper_controls": {"mutated": "payload.summary of seq 2 (assistant receipt ORD-1)",
                     "chain_replay": tv, "rederived_rundown_diverges": not tsame},
 "final_state": {"entries": len(chain), "chain_head": chain[-1]['hash']},
 "verdict": f"ASSISTANT STAGE REPLAY: {verdict}",
}
with open(os.path.join(HERE, 'segment.json'), 'w') as f:
    f.write(json.dumps(segment, indent=1, ensure_ascii=False) + "\n")
print(f"ASSISTANT STAGE REPLAY: {verdict}")
sys.exit(0 if ok else 1)
