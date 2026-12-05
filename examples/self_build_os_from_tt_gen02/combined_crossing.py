#!/usr/bin/env python3
"""OS stage: node, app, browser, and OS - each derived from its own table,
combined, and born together at the time of one crossing. The OS boots to
host the act; inside it, the app derives the Entity's face from the proof
chain, the browser presents the app's record, the node crosses, the OS
dispatches the crossing, four standings are reached by four replays, and
all four release. The proof chain is read, never written."""
import json, os, subprocess, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, 'stage_run')
FACED = os.path.join(HERE, 'faced_proof_chain.jsonl')
def run(cmd): return subprocess.run(cmd, capture_output=True, text=True).stdout.strip()
def jrun(cmd): return json.loads(run(cmd))
os.makedirs(WORK, exist_ok=True)
od, nd, ad, bd = (os.path.join(WORK, x) for x in ('os', 'node', 'app', 'browser'))
for g, t, d in [('generate_os.py', 'os_table_gen01.json', od), ('generate_node.py', 'node_table_gen04.json', nd),
                ('generate_app.py', 'app_table_gen01.json', ad), ('generate_browser.py', 'browser_table_gen01.json', bd)]:
    print(run([sys.executable, os.path.join(HERE, g), os.path.join(HERE, t), d]))
os_, node, app, br = (os.path.join(x, y) for x, y in [(od, 'os.py'), (nd, 'node.py'), (ad, 'app.py'), (bd, 'browser.py')])
app_chain, node_chain = os.path.join(ad, 'chain.jsonl'), os.path.join(nd, 'chain.jsonl')
print('OS dispatch before boot (must refuse):', run([sys.executable, os_, 'dispatch', 'admit', 'SV-011/crossing']))
print('OS boot:', run([sys.executable, os_, 'boot', FACED, 'combined crossing, OS stage']))
print('node genesis:', run([sys.executable, node, 'genesis', 'combined crossing, OS stage']))
print('app invoke:', run([sys.executable, app, 'invoke', FACED, 'combined crossing, OS stage']))
d = jrun([sys.executable, app, 'derive', FACED]); print('app derived face:', json.dumps(d['face']))
xid = d['face']['head'][:16]
print('browser open:', run([sys.executable, br, 'open', app_chain, 'combined crossing, OS stage']))
print('browser request:', run([sys.executable, br, 'request', json.dumps({'crossing_id': xid, 'destination': 'SV-011/crossing'})]))
p = jrun([sys.executable, br, 'present', app_chain]); print('browser presents:', json.dumps(p['presentation']))
print('OS submit (the work order):', run([sys.executable, os_, 'submit', json.dumps({'crossing_id': xid, 'work': 'host the combined crossing'})]))
print('app submit:', run([sys.executable, app, 'submit', json.dumps({'crossing_id': xid, 'act': 'presented by the browser'})]))
print('node ingress:', run([sys.executable, node, 'ingress', json.dumps({'crossing_id': xid, 'from_app': True})]))
print('node cross:', run([sys.executable, node, 'cross', 'admit', 'SV-011/crossing']))
print('app cross:', run([sys.executable, app, 'cross', 'admit', 'SV-011/crossing']))
print('browser navigate:', run([sys.executable, br, 'navigate', 'admit', 'SV-011/crossing']))
print('OS dispatch:', run([sys.executable, os_, 'dispatch', 'admit', 'SV-011/crossing', json.dumps({'crossing_id': xid, 'destination': 'SV-011/crossing'})]))
print('OS read:', run([sys.executable, os_, 'read']))
print('node standing:', run([sys.executable, node, 'claim', 'OS-stage crossing stands']), run([sys.executable, node, 'standing']))
print('app standing:', run([sys.executable, app, 'claim', 'the faced record stands']), run([sys.executable, app, 'standing', FACED]))
print('browser standing:', run([sys.executable, br, 'claim', 'what it presents stands']), run([sys.executable, br, 'standing', app_chain]))
print('OS standing (by the hosted node record):', run([sys.executable, os_, 'claim', 'the hosted acts stand']), run([sys.executable, os_, 'standing', node_chain]))
print('browser close:', run([sys.executable, br, 'close']))
print('app release:', run([sys.executable, app, 'release']))
print('node release:', run([sys.executable, node, 'release']))
print('OS shutdown:', run([sys.executable, os_, 'shutdown']))
os.makedirs(os.path.join(HERE, 'crossings'), exist_ok=True)
for src, dst in [(node_chain, 'node_chain.jsonl'), (app_chain, 'app_chain.jsonl'),
                 (os.path.join(bd, 'chain.jsonl'), 'browser_chain.jsonl'), (os.path.join(od, 'chain.jsonl'), 'os_chain.jsonl')]:
    shutil.copy(src, os.path.join(HERE, 'crossings', dst))
print('four chains packaged to crossings/')
