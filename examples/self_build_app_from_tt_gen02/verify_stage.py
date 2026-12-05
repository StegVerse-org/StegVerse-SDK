#!/usr/bin/env python3
"""GEN 02 - extended with the regeneration gates GEN 01 lacked: the combined
birth is re-run from the packaged generators in a temp directory and both
produced chains must equal the packaged crossings chains BYTE FOR BYTE.
GEN 01 verified the packaged chains replay and conform, which a random
genesis identity passes; reproducibility is a byte property.

Verify the APP stage segment: replay both packaged chains; every entry a
row of its table; the app's derivation cites the faced proof chain's head
and its replay MATCH; the combined crossing_id links the two chains; both
standings were reached by replay. Standard library only."""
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
ok = True
def gate(name, good):
    global ok; ok &= bool(good); print(('PASS' if good else 'FAIL'), name)
nt = json.load(open(os.path.join(HERE, 'node_table_gen04.json')))
at = json.load(open(os.path.join(HERE, 'app_table_gen01.json')))
faced = load(os.path.join(HERE, 'faced_proof_chain.jsonl'))
fv, fhead = replay(faced)
gate(f'faced proof chain replays {fv}', fv == 'MATCH')
nes = load(os.path.join(HERE, 'crossings', 'node_chain.jsonl'))
aes = load(os.path.join(HERE, 'crossings', 'app_chain.jsonl'))
nv, _ = replay(nes); av, _ = replay(aes)
gate(f'node chain replay {nv}', nv == 'MATCH'); gate(f'app chain replay {av}', av == 'MATCH')
nst = conform(nes, nt); ast = conform(aes, at)
gate('node trajectory is GEN 04 rows, ends STANDING', bool(nst) and nst['STANDING'] == 'STANDING')
gate('app trajectory is APP GEN 01 rows, ends STANDING', bool(ast) and ast['STANDING'] == 'STANDING')
bind = [e['content'] for e in aes if e['content'].get('member', {}).get('form') == 'record_binding']
gate('app bound to the faced chain at invocation, head matches', bool(bind) and bind[0]['member']['faced_head_at_invocation'] == fhead)
nx = [e['content'] for e in nes if (e['content'].get('payload') if isinstance(e['content'].get('payload'), dict) else {}).get('crossing_id')]
ax = [e['content'] for e in aes if (e['content'].get('payload') if isinstance(e['content'].get('payload'), dict) else {}).get('crossing_id')]
gate('one combined crossing links both chains', bool(nx) and bool(ax) and nx[0]['payload']['crossing_id'] == ax[0]['payload']['crossing_id'])
import shutil, subprocess, tempfile
with tempfile.TemporaryDirectory() as td:
    for fn in os.listdir(HERE):
        if fn in ('crossings', 'stage_run') or fn.endswith('.md'): continue
        p = os.path.join(HERE, fn)
        if os.path.isfile(p): shutil.copy(p, os.path.join(td, fn))
    r = subprocess.run([sys.executable, os.path.join(td, 'combined_crossing.py')], capture_output=True, text=True, cwd=td)
    gate('combined birth re-runs clean from the packaged generators', r.returncode == 0)
    for fn in ('node_chain.jsonl', 'app_chain.jsonl'):
        rebuilt = open(os.path.join(td, 'crossings', fn), 'rb').read()
        filed = open(os.path.join(HERE, 'crossings', fn), 'rb').read()
        gate(f'regenerated {fn} byte-identical to packaged chain', rebuilt == filed)
print('APP STAGE REPLAY:', 'MATCH' if ok else 'NON_MATCH')
sys.exit(0 if ok else 1)
