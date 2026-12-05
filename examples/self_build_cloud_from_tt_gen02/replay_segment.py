#!/usr/bin/env python3
"""GEN 02 - extended with the regeneration gates GEN 01 lacked: the combined
birth is re-run from the packaged generators in a temp directory and all
seven produced chains must equal the packaged crossings chains BYTE FOR
BYTE. GEN 01 verified the packaged chains replay and conform, which a
random genesis identity passes; reproducibility is a byte property.

Verify the cloud stage segment: seven chains replay; every entry a row of
its table; bindings hold; one crossing_id links all seven; the cloud's
trajectory passes through DEGRADED and returns to CURRENT, and its STANDING
- derived from the placement records after the loss - stands.
Standard library only."""
import json, hashlib, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':')).encode()
def load(p): return [json.loads(l) for l in open(p) if l.strip()]
def replay(es):
    prev, v = 'GENESIS', 'MATCH'
    for e in es:
        if e['prev'] != prev or e['hash'] != hashlib.sha256(e['prev'].encode() + canon(e['content'])).hexdigest(): v = 'NON_MATCH'
        prev = e['hash']
    return v, prev
def conform(es, table):
    rows = {(a['aspect'], r['from'], r['to']) for a in table['aspects'] for r in a['rows']}
    st = {a['aspect']: a['initial'] for a in table['aspects']}
    for e in es:
        c = e['content']
        if (c['aspect'], c['from'], c['to']) not in rows: return None
        if c.get('index_in_pair') == 1: continue
        if c['from'] != st[c['aspect']]: return None
        st[c['aspect']] = c['to']
    return st
def xid_of(es):
    for e in es:
        p = e['content'].get('payload')
        if isinstance(p, dict) and p.get('crossing_id'): return p['crossing_id']
ok = True
def gate(name, good):
    global ok; ok &= bool(good); print(('PASS' if good else 'FAIL'), name)
tabs = {k: json.load(open(os.path.join(HERE, f))) for k, f in [('node', 'node_table_gen05.json'), ('app', 'app_table_gen01.json'), ('browser', 'browser_table_gen01.json'), ('os', 'os_table_gen01.json'), ('network', 'network_table_gen01.json'), ('vm', 'vm_table_gen01.json'), ('cloud', 'cloud_table_gen01.json')]}
fv, fhead = replay(load(os.path.join(HERE, 'faced_proof_chain.jsonl')))
gate(f'faced proof chain replays {fv}', fv == 'MATCH')
chs = {k: load(os.path.join(HERE, 'crossings', f'{k}_chain.jsonl')) for k in tabs}
for k, es in chs.items():
    v, _ = replay(es); gate(f'{k} chain replay {v}', v == 'MATCH')
sts = {k: conform(chs[k], tabs[k]) for k in tabs}
gate('all seven trajectories are table rows ending STANDING', all(s and s['STANDING'] == 'STANDING' for s in sts.values()))
cb = [e['content'] for e in chs['cloud'] if e['content'].get('member', {}).get('form') == 'pool_binding']
gate('cloud summon bound to the faced proof chain head', bool(cb) and cb[0]['member']['faced_head_at_summon'] == fhead)
gate('one combined crossing links all seven chains', len({xid_of(es) for es in chs.values()}) == 1 and xid_of(chs['cloud']) is not None)
deg = [e['content'] for e in chs['cloud'] if e['content'].get('aspect') == 'READABILITY' and e['content'].get('to') == 'DEGRADED']
gate('the cloud trajectory was DEGRADED by a localized member loss and re-derived CURRENT, standing intact',
     bool(deg) and deg[0].get('payload', {}).get('downstream') == 'SHADOWED' and sts['cloud']['READABILITY'] == 'CURRENT' and sts['cloud']['STANDING'] == 'STANDING')
import shutil, subprocess, tempfile
with tempfile.TemporaryDirectory() as td:
    for fn in os.listdir(HERE):
        if fn in ('crossings', 'stage_run') or fn.endswith('.md'): continue
        p = os.path.join(HERE, fn)
        if os.path.isfile(p): shutil.copy(p, os.path.join(td, fn))
    r = subprocess.run([sys.executable, os.path.join(td, 'combined_crossing.py')], capture_output=True, text=True, cwd=td)
    gate('combined birth re-runs clean from the packaged generators', r.returncode == 0)
    for fn in ('node_chain.jsonl', 'app_chain.jsonl', 'browser_chain.jsonl', 'os_chain.jsonl', 'network_chain.jsonl', 'vm_chain.jsonl', 'cloud_chain.jsonl'):
        rebuilt = open(os.path.join(td, 'crossings', fn), 'rb').read()
        filed = open(os.path.join(HERE, 'crossings', fn), 'rb').read()
        gate(f'regenerated {fn} byte-identical to packaged chain', rebuilt == filed)
print('CLOUD STAGE REPLAY:', 'MATCH' if ok else 'NON_MATCH')
sys.exit(0 if ok else 1)
