#!/usr/bin/env python3
"""Browser stage: node, app, and browser - each derived from its own table,
combined, and born together at the time of one crossing. The browser
presents what the app derives from the Entity's proof chain. All three
release at the crossing's receipt. The proof chain is read, never written."""
import json, os, subprocess, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, 'stage_run')
FACED = os.path.join(HERE, 'faced_proof_chain.jsonl')
def run(cmd): return subprocess.run(cmd, capture_output=True, text=True).stdout.strip()
def jrun(cmd): return json.loads(run(cmd))
os.makedirs(WORK, exist_ok=True)
nd, ad, bd = (os.path.join(WORK, x) for x in ('node', 'app', 'browser'))
print(run([sys.executable, os.path.join(HERE, 'generate_node.py'), os.path.join(HERE, 'node_table_gen04.json'), nd]))
print(run([sys.executable, os.path.join(HERE, 'generate_app.py'), os.path.join(HERE, 'app_table_gen01.json'), ad]))
print(run([sys.executable, os.path.join(HERE, 'generate_browser.py'), os.path.join(HERE, 'browser_table_gen01.json'), bd]))
node, app, br = os.path.join(nd, 'node.py'), os.path.join(ad, 'app.py'), os.path.join(bd, 'browser.py')
app_chain = os.path.join(ad, 'chain.jsonl')
print('browser navigate before opening (must refuse):', run([sys.executable, br, 'navigate', 'admit', 'SV-011/crossing']))
print('node genesis:', run([sys.executable, node, 'genesis', 'combined crossing, browser stage']))
print('app invoke:', run([sys.executable, app, 'invoke', FACED, 'combined crossing, browser stage']))
d = jrun([sys.executable, app, 'derive', FACED]); print('app derived face:', json.dumps(d['face']))
xid = d['face']['head'][:16]
print('browser open (tab faces the app chain):', run([sys.executable, br, 'open', app_chain, 'combined crossing, browser stage']))
print('browser request:', run([sys.executable, br, 'request', json.dumps({'crossing_id': xid, 'destination': 'SV-011/crossing'})]))
p = jrun([sys.executable, br, 'present', app_chain]); print('browser presents the app chain:', json.dumps(p['presentation']))
print('app submit:', run([sys.executable, app, 'submit', json.dumps({'crossing_id': xid, 'act': 'presented by the browser'})]))
print('node ingress:', run([sys.executable, node, 'ingress', json.dumps({'crossing_id': xid, 'from_app': True})]))
print('node cross:', run([sys.executable, node, 'cross', 'admit', 'SV-011/crossing']))
print('app cross:', run([sys.executable, app, 'cross', 'admit', 'SV-011/crossing']))
print('browser navigate:', run([sys.executable, br, 'navigate', 'admit', 'SV-011/crossing']))
print('node standing:', run([sys.executable, node, 'claim', 'browser-stage crossing stands']), run([sys.executable, node, 'standing']))
print('app standing:', run([sys.executable, app, 'claim', 'the faced record stands']), run([sys.executable, app, 'standing', FACED]))
print('browser standing:', run([sys.executable, br, 'claim', 'what it presents stands']), run([sys.executable, br, 'standing', app_chain]))
print('browser close:', run([sys.executable, br, 'close']))
print('app release:', run([sys.executable, app, 'release']))
print('node release:', run([sys.executable, node, 'release']))
os.makedirs(os.path.join(HERE, 'crossings'), exist_ok=True)
for src, dst in [(os.path.join(nd, 'chain.jsonl'), 'node_chain.jsonl'), (app_chain, 'app_chain.jsonl'), (os.path.join(bd, 'chain.jsonl'), 'browser_chain.jsonl')]:
    shutil.copy(src, os.path.join(HERE, 'crossings', dst))
print('three chains packaged to crossings/')
