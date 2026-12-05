#!/usr/bin/env python3
"""Verify the VM stage segment: six chains replay; every entry a row of
its table; bindings hold; one crossing_id links all six; the VM's
trajectory passes through REPLACED and returns to CURRENT, and its
STANDING - taken before the replacement - still stands after it.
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
tabs = {k: json.load(open(os.path.join(HERE, f))) for k, f in [('node', 'node_table_gen04.json'), ('app', 'app_table_gen01.json'), ('browser', 'browser_table_gen01.json'), ('os', 'os_table_gen01.json'), ('network', 'network_table_gen01.json'), ('vm', 'vm_table_gen01.json')]}
fv, fhead = replay(load(os.path.join(HERE, 'faced_proof_chain.jsonl')))
gate(f'faced proof chain replays {fv}', fv == 'MATCH')
chs = {k: load(os.path.join(HERE, 'crossings', f'{k}_chain.jsonl')) for k in tabs}
for k, es in chs.items():
    v, _ = replay(es); gate(f'{k} chain replay {v}', v == 'MATCH')
sts = {k: conform(chs[k], tabs[k]) for k in tabs}
gate('all six trajectories are table rows ending STANDING', all(s and s['STANDING'] == 'STANDING' for s in sts.values()))
vb = [e['content'] for e in chs['vm'] if e['content'].get('member', {}).get('form') == 'record_binding']
gate('VM provision bound to the faced proof chain head', bool(vb) and vb[0]['member']['faced_head_at_provision'] == fhead)
gate('one combined crossing links all six chains', len({xid_of(es) for es in chs.values()}) == 1 and xid_of(chs['vm']) is not None)
rep = [e['content'] for e in chs['vm'] if e['content'].get('aspect') == 'READABILITY' and e['content'].get('to') == 'REPLACED']
prov = [e['content'] for e in chs['vm'] if e['content'].get('member', {}).get('form') == 'provision_receipt']
gate('the VM trajectory was REPLACED, reborn, and re-derived CURRENT', bool(rep) and len(prov) == 2 and sts['vm']['READABILITY'] == 'CURRENT')
gate('the VM standing taken before replacement still stands after it', sts['vm']['STANDING'] == 'STANDING')
print('VM STAGE REPLAY:', 'MATCH' if ok else 'NON_MATCH')
sys.exit(0 if ok else 1)
