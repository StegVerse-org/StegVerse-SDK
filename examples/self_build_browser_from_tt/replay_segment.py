#!/usr/bin/env python3
"""Verify the BROWSER stage segment: three chains replay; every entry a row
of its table; the app bound to the proof chain's head; the browser bound to
an app-chain head that stands in the final app chain; one crossing_id links
all three; all standings reached by replay. Standard library only."""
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
nt = json.load(open(os.path.join(HERE, 'node_table_gen04.json')))
at = json.load(open(os.path.join(HERE, 'app_table_gen01.json')))
bt = json.load(open(os.path.join(HERE, 'browser_table_gen01.json')))
fv, fhead = replay(load(os.path.join(HERE, 'faced_proof_chain.jsonl')))
gate(f'faced proof chain replays {fv}', fv == 'MATCH')
nes, aes, bes = (load(os.path.join(HERE, 'crossings', f)) for f in ('node_chain.jsonl', 'app_chain.jsonl', 'browser_chain.jsonl'))
for name, es in [('node', nes), ('app', aes), ('browser', bes)]:
    v, _ = replay(es); gate(f'{name} chain replay {v}', v == 'MATCH')
nst, ast, bst = conform(nes, nt), conform(aes, at), conform(bes, bt)
gate('all three trajectories are table rows ending STANDING', all(s and s['STANDING'] == 'STANDING' for s in (nst, ast, bst)))
bind = [e['content'] for e in aes if e['content'].get('member', {}).get('form') == 'record_binding']
gate('app bound to the faced proof chain head', bool(bind) and bind[0]['member']['faced_head_at_invocation'] == fhead)
bbind = [e['content'] for e in bes if e['content'].get('member', {}).get('form') == 'record_binding']
app_hashes = {e['hash'] for e in aes}
gate('browser bound to an app-chain head that stands in the final app chain', bool(bbind) and bbind[0]['member']['faced_head_at_opening'] in app_hashes)
gate('one combined crossing links all three chains', xid_of(nes) == xid_of(aes) == xid_of(bes) is not None)
print('BROWSER STAGE REPLAY:', 'MATCH' if ok else 'NON_MATCH')
sys.exit(0 if ok else 1)
