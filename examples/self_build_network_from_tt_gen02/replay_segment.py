#!/usr/bin/env python3
"""GEN02 NETWORK identity-mint cure candidate. Replays the filed segment and
regenerates its five chains in an isolated fresh directory, comparing bytes.
Verify the NETWORK stage segment: five chains replay; every entry a row
of its table; bindings hold; one crossing_id links all five; the network's
trajectory passes through DEGRADED and returns to CURRENT; five standings
by replay. Standard library only."""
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
tabs = {k: json.load(open(os.path.join(HERE, f))) for k, f in [('node', 'node_table_gen04.json'), ('app', 'app_table_gen01.json'), ('browser', 'browser_table_gen01.json'), ('os', 'os_table_gen01.json'), ('network', 'network_table_gen01.json')]}
fv, fhead = replay(load(os.path.join(HERE, 'faced_proof_chain.jsonl')))
gate(f'faced proof chain replays {fv}', fv == 'MATCH')
chs = {k: load(os.path.join(HERE, 'crossings', f'{k}_chain.jsonl')) for k in tabs}
for k, es in chs.items():
    v, _ = replay(es); gate(f'{k} chain replay {v}', v == 'MATCH')
sts = {k: conform(chs[k], tabs[k]) for k in tabs}
gate('all five trajectories are table rows ending STANDING', all(s and s['STANDING'] == 'STANDING' for s in sts.values()))
ab = [e['content'] for e in chs['app'] if e['content'].get('member', {}).get('form') == 'record_binding']
gate('app bound to the faced proof chain head', bool(ab) and ab[0]['member']['faced_head_at_invocation'] == fhead)
bb = [e['content'] for e in chs['browser'] if e['content'].get('member', {}).get('form') == 'record_binding']
gate('browser bound to an app-chain head in the final app chain', bool(bb) and bb[0]['member']['faced_head_at_opening'] in {e['hash'] for e in chs['app']})
ob = [e['content'] for e in chs['os'] if e['content'].get('member', {}).get('form') == 'record_binding']
gate('OS boot bound to the faced proof chain head', bool(ob) and ob[0]['member']['faced_head_at_boot'] == fhead)
nb = [e['content'] for e in chs['network'] if e['content'].get('member', {}).get('form') == 'record_binding']
gate('network link bound to the faced proof chain head', bool(nb) and nb[0]['member']['faced_head_at_link'] == fhead)
gate('one combined crossing links all five chains', len({xid_of(es) for es in chs.values()}) == 1 and xid_of(chs['network']) is not None)
deg = [e['content'] for e in chs['network'] if e['content'].get('aspect') == 'READABILITY' and e['content'].get('to') == 'DEGRADED']
gate('the network trajectory localized a degradation and returned to CURRENT', bool(deg) and sts['network']['READABILITY'] == 'CURRENT')
birth = [e['content'].get('member', {}) for e in chs['node']
         if e['content'].get('member', {}).get('form') == 'birth_receipt']
identities = [e['content'].get('member', {}) for e in chs['node']
              if e['content'].get('member', {}).get('form') == 'identity_binding']
expected_identity = hashlib.sha256((tabs['node']['table_digest'] + '|' + birth[0]['act']).encode()).hexdigest() if len(birth) == 1 else None
gate('node identity derives from the pinned table digest and its birth act',
     len(identities) == 1 and identities[0].get('identity') == expected_identity
     and identities[0].get('derived_from') == 'table digest + birth act')
import shutil, subprocess, tempfile
with tempfile.TemporaryDirectory(prefix='network-gen02-replay-') as td:
    for fn in os.listdir(HERE):
        path = os.path.join(HERE, fn)
        if fn in ('crossings', 'stage_run') or fn.endswith('.md'):
            continue
        if os.path.isfile(path):
            shutil.copy(path, os.path.join(td, fn))
    cmd = [sys.executable, '-I', '-B'] + (['-O'] if sys.flags.optimize else [])
    result = subprocess.run(cmd + [os.path.join(td, 'combined_crossing.py')],
                            capture_output=True, text=True, cwd=td)
    gate('combined birth re-runs clean from the packaged generators', result.returncode == 0)
    for key in ('node', 'app', 'browser', 'os', 'network'):
        filename = key + '_chain.jsonl'
        regenerated = os.path.join(td, 'crossings', filename)
        same = (os.path.isfile(regenerated)
                and open(regenerated, 'rb').read()
                == open(os.path.join(HERE, 'crossings', filename), 'rb').read())
        gate('regenerated ' + filename + ' byte-identical to packaged chain', same)
print('NETWORK STAGE REPLAY:', 'MATCH' if ok else 'NON_MATCH')
sys.exit(0 if ok else 1)
