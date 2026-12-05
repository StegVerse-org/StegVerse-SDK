#!/usr/bin/env python3
"""Network stage: node, app, browser, OS, and network - each derived from
its own table, combined, and born together at the time of one crossing.
The network links for the act; mid-act a loss is localized on a named
segment and downstream work reads SHADOWED until the path is re-derived
CURRENT; then the crossing transits, five standings are reached by five
replays, and all five release, the network unlinking last. The proof
chain is read, never written."""
import json, os, subprocess, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, 'stage_run')
FACED = os.path.join(HERE, 'faced_proof_chain.jsonl')
def run(cmd): return subprocess.run(cmd, capture_output=True, text=True).stdout.strip()
def jrun(cmd): return json.loads(run(cmd))
os.makedirs(WORK, exist_ok=True)
gens = [('generate_network.py', 'network_table_gen01.json', 'net'), ('generate_os.py', 'os_table_gen01.json', 'os'),
        ('generate_node.py', 'node_table_gen04.json', 'node'), ('generate_app.py', 'app_table_gen01.json', 'app'),
        ('generate_browser.py', 'browser_table_gen01.json', 'browser')]
dirs = {}
for g, t, k in gens:
    dirs[k] = os.path.join(WORK, k)
    print(run([sys.executable, os.path.join(HERE, g), os.path.join(HERE, t), dirs[k]]))
net, os_, node, app, br = (os.path.join(dirs[k], f) for k, f in [('net', 'network.py'), ('os', 'os.py'), ('node', 'node.py'), ('app', 'app.py'), ('browser', 'browser.py')])
app_chain, node_chain, os_chain = (os.path.join(dirs[k], 'chain.jsonl') for k in ('app', 'node', 'os'))
print('network transit before link (must refuse):', run([sys.executable, net, 'transit', 'admit', 'SV-011/crossing']))
print('network link:', run([sys.executable, net, 'link', FACED, 'combined crossing, network stage']))
print('OS boot:', run([sys.executable, os_, 'boot', FACED, 'combined crossing, network stage']))
print('node genesis:', run([sys.executable, node, 'genesis', 'combined crossing, network stage']))
print('app invoke:', run([sys.executable, app, 'invoke', FACED, 'combined crossing, network stage']))
d = jrun([sys.executable, app, 'derive', FACED]); print('app derived face:', json.dumps(d['face']))
xid = d['face']['head'][:16]
print('browser open:', run([sys.executable, br, 'open', app_chain, 'combined crossing, network stage']))
print('browser request:', run([sys.executable, br, 'request', json.dumps({'crossing_id': xid, 'destination': 'SV-011/crossing'})]))
p = jrun([sys.executable, br, 'present', app_chain]); print('browser presents:', json.dumps(p['presentation']))
print('network submit:', run([sys.executable, net, 'submit', json.dumps({'crossing_id': xid, 'transmission': 'the combined crossing'})]))
print('network sense:', run([sys.executable, net, 'sense']))
print('network degrade (StegNeuro localizes a loss):', run([sys.executable, net, 'degrade', 'segment link->os']))
print('network sense while degraded:', run([sys.executable, net, 'sense']))
print('OS submit:', run([sys.executable, os_, 'submit', json.dumps({'crossing_id': xid, 'work': 'host the combined crossing'})]))
print('app submit:', run([sys.executable, app, 'submit', json.dumps({'crossing_id': xid, 'act': 'presented by the browser'})]))
print('node ingress:', run([sys.executable, node, 'ingress', json.dumps({'crossing_id': xid, 'from_app': True})]))
print('node cross:', run([sys.executable, node, 'cross', 'admit', 'SV-011/crossing']))
print('app cross:', run([sys.executable, app, 'cross', 'admit', 'SV-011/crossing']))
print('browser navigate:', run([sys.executable, br, 'navigate', 'admit', 'SV-011/crossing']))
print('OS dispatch:', run([sys.executable, os_, 'dispatch', 'admit', 'SV-011/crossing', json.dumps({'crossing_id': xid, 'destination': 'SV-011/crossing'})]))
print('network transit:', run([sys.executable, net, 'transit', 'admit', 'SV-011/crossing', json.dumps({'crossing_id': xid, 'destination': 'SV-011/crossing'})]))
print('node standing:', run([sys.executable, node, 'claim', 'network-stage crossing stands']), run([sys.executable, node, 'standing']))
print('app standing:', run([sys.executable, app, 'claim', 'the faced record stands']), run([sys.executable, app, 'standing', FACED]))
print('browser standing:', run([sys.executable, br, 'claim', 'what it presents stands']), run([sys.executable, br, 'standing', app_chain]))
print('OS standing (by the hosted node record):', run([sys.executable, os_, 'claim', 'the hosted acts stand']), run([sys.executable, os_, 'standing', node_chain]))
print('network standing (by the carried OS record):', run([sys.executable, net, 'claim', 'what it carried stands']), run([sys.executable, net, 'standing', os_chain]))
print('browser close:', run([sys.executable, br, 'close']))
print('app release:', run([sys.executable, app, 'release']))
print('node release:', run([sys.executable, node, 'release']))
print('OS shutdown:', run([sys.executable, os_, 'shutdown']))
print('network unlink:', run([sys.executable, net, 'unlink']))
os.makedirs(os.path.join(HERE, 'crossings'), exist_ok=True)
for k, dst in [('node', 'node_chain.jsonl'), ('app', 'app_chain.jsonl'), ('browser', 'browser_chain.jsonl'), ('os', 'os_chain.jsonl'), ('net', 'network_chain.jsonl')]:
    shutil.copy(os.path.join(dirs[k], 'chain.jsonl'), os.path.join(HERE, 'crossings', dst))
print('five chains packaged to crossings/')
