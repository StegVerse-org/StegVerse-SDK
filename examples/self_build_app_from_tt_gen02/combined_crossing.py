#!/usr/bin/env python3
"""The combined birth: node and app derived separately, combined, and born
together at the time of one crossing. Run from the package directory.
The app faces the SV-011 proof chain (read-only: derivation never writes
the faced record). The crossing is the demo's own - it receipts on the
node and app chains built here, NOT on the Entity's proof chain."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, 'stage_run')
FACED = os.path.join(HERE, 'faced_proof_chain.jsonl')
def run(cmd):
    out = subprocess.run(cmd, capture_output=True, text=True)
    return out.stdout.strip()
def jrun(cmd): return json.loads(run(cmd))
os.makedirs(WORK, exist_ok=True)
node_dir, app_dir = os.path.join(WORK, 'node'), os.path.join(WORK, 'app')
print(run([sys.executable, os.path.join(HERE, 'generate_node.py'), os.path.join(HERE, 'node_table_gen04.json'), node_dir]))
print(run([sys.executable, os.path.join(HERE, 'generate_app.py'), os.path.join(HERE, 'app_table_gen01.json'), app_dir]))
node, app = os.path.join(node_dir, 'node.py'), os.path.join(app_dir, 'app.py')
print('app cross before invocation (must refuse):', run([sys.executable, app, 'cross', 'admit', 'SV-011']))
print('node genesis:', run([sys.executable, node, 'genesis', 'combined crossing, app stage']))
print('app invoke:', run([sys.executable, app, 'invoke', FACED, 'combined crossing, app stage']))
d = jrun([sys.executable, app, 'derive', FACED])
print('app derived face:', json.dumps(d['face']))
xid = d['face']['head'][:16]
print('app submit:', run([sys.executable, app, 'submit', json.dumps({'crossing_id': xid, 'act': 'witness the founding segment'})]))
print('node ingress:', run([sys.executable, node, 'ingress', json.dumps({'crossing_id': xid, 'from_app': True})]))
print('node cross:', run([sys.executable, node, 'cross', 'admit', 'SV-011/crossing']))
print('app cross:', run([sys.executable, app, 'cross', 'admit', 'SV-011/crossing']))
print('node claim/standing:', run([sys.executable, node, 'claim', 'combined crossing stands']), run([sys.executable, node, 'standing']))
print('app claim/standing:', run([sys.executable, app, 'claim', 'the faced record stands']), run([sys.executable, app, 'standing', FACED]))
print('app release:', run([sys.executable, app, 'release']))
print('node release:', run([sys.executable, node, 'release']))
import shutil
os.makedirs(os.path.join(HERE, 'crossings'), exist_ok=True)
for src, dst in [(os.path.join(node_dir, 'chain.jsonl'), os.path.join(HERE, 'crossings', 'node_chain.jsonl')),
                 (os.path.join(app_dir, 'chain.jsonl'), os.path.join(HERE, 'crossings', 'app_chain.jsonl'))]:
    shutil.copy(src, dst)
print('crossing chains packaged to crossings/')
