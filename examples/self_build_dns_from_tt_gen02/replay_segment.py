#!/usr/bin/env python3
"""GEN 02 - extended with the regeneration gates GEN 01 lacked: the combined
birth is re-run from the packaged generators in a temp directory and all
eight produced chains must equal the packaged crossings chains BYTE FOR
BYTE. GEN 01 verified the packaged chains replay and conform, which a
random genesis identity passes; reproducibility is a byte property.

Verify the DNS stage segment: eight chains replay; every entry a row of
its table; bindings hold; one crossing_id links all eight; the name's
trajectory passes through STALE - the bound record moved - and returns to
CURRENT by re-derivation, and its STANDING is taken by replay of the record
it names. Standard library only."""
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
tabs = {k: json.load(open(os.path.join(HERE, f))) for k, f in [('node', 'node_table_gen05.json'), ('app', 'app_table_gen01.json'), ('browser', 'browser_table_gen01.json'), ('os', 'os_table_gen01.json'), ('network', 'network_table_gen01.json'), ('vm', 'vm_table_gen01.json'), ('cloud', 'cloud_table_gen01.json'), ('dns', 'dns_table_gen01.json')]}
fv, fhead = replay(load(os.path.join(HERE, 'faced_proof_chain.jsonl')))
gate(f'faced proof chain replays {fv}', fv == 'MATCH')
chs = {k: load(os.path.join(HERE, 'crossings', f'{k}_chain.jsonl')) for k in tabs}
for k, es in chs.items():
    v, _ = replay(es); gate(f'{k} chain replay {v}', v == 'MATCH')
sts = {k: conform(chs[k], tabs[k]) for k in tabs}
gate('all eight trajectories are table rows ending STANDING', all(s and s['STANDING'] == 'STANDING' for s in sts.values()))
db = [e['content'] for e in chs['dns'] if e['content'].get('member', {}).get('form') == 'record_binding']
gate('DNS registration bound to the faced proof chain head', bool(db) and db[0]['member']['bound_head_at_registration'] == fhead)
gate('one combined crossing links all eight chains', len({xid_of(es) for es in chs.values()}) == 1 and xid_of(chs['dns']) is not None)
stale = [e['content'] for e in chs['dns'] if e['content'].get('aspect') == 'READABILITY' and e['content'].get('to') == 'STALE']
gate('the name read STALE when the bound record moved and re-derived CURRENT, standing intact',
     bool(stale) and stale[0].get('payload', {}).get('downstream') == 'SHADOWED' and sts['dns']['READABILITY'] == 'CURRENT' and sts['dns']['STANDING'] == 'STANDING')
import shutil, subprocess, tempfile
with tempfile.TemporaryDirectory() as td:
    for fn in os.listdir(HERE):
        if fn in ('crossings', 'stage_run') or fn.endswith('.md'): continue
        p = os.path.join(HERE, fn)
        if os.path.isfile(p): shutil.copy(p, os.path.join(td, fn))
    r = subprocess.run([sys.executable, os.path.join(td, 'combined_crossing.py')], capture_output=True, text=True, cwd=td)
    gate('combined birth re-runs clean from the packaged generators', r.returncode == 0)
    for fn in ('node_chain.jsonl', 'app_chain.jsonl', 'browser_chain.jsonl', 'os_chain.jsonl', 'network_chain.jsonl', 'vm_chain.jsonl', 'cloud_chain.jsonl', 'dns_chain.jsonl'):
        rebuilt = open(os.path.join(td, 'crossings', fn), 'rb').read()
        filed = open(os.path.join(HERE, 'crossings', fn), 'rb').read()
        gate(f'regenerated {fn} byte-identical to packaged chain', rebuilt == filed)
print('DNS STAGE REPLAY:', 'MATCH' if ok else 'NON_MATCH')
sys.exit(0 if ok else 1)
