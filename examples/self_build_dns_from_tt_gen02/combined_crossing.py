#!/usr/bin/env python3
"""DNS stage: node, app, browser, OS, network, VM, cloud, and DNS - each
derived from its own table, combined, and born together at the time of one
crossing. A name is registered against the proof chain; it resolves by
derivation at query time; mid-life the bound record moves, the name reads
STALE with its resolutions SHADOWED, and it is re-derived CURRENT against
the record as it now stands - the name's standing taken by replay of the
record it names. The proof chain is read, never written."""
import json, os, subprocess, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, 'stage_run')
FACED = os.path.join(HERE, 'faced_proof_chain.jsonl')
def run(cmd): return subprocess.run(cmd, capture_output=True, text=True).stdout.strip()
def jrun(cmd): return json.loads(run(cmd))
os.makedirs(WORK, exist_ok=True)
gens = [('generate_dns.py', 'dns_table_gen01.json', 'dns'), ('generate_cloud.py', 'cloud_table_gen01.json', 'cloud'),
        ('generate_vm.py', 'vm_table_gen01.json', 'vm'), ('generate_network.py', 'network_table_gen01.json', 'net'),
        ('generate_os.py', 'os_table_gen01.json', 'os'), ('generate_node.py', 'node_table_gen05.json', 'node'),
        ('generate_app.py', 'app_table_gen01.json', 'app'), ('generate_browser.py', 'browser_table_gen01.json', 'browser')]
dirs = {}
for g, t, k in gens:
    dirs[k] = os.path.join(WORK, k)
    print(run([sys.executable, os.path.join(HERE, g), os.path.join(HERE, t), dirs[k]]))
dns, cloud, vm, net, os_, node, app, br = (os.path.join(dirs[k], f) for k, f in [('dns', 'dns.py'), ('cloud', 'cloud.py'), ('vm', 'vm.py'), ('net', 'network.py'), ('os', 'os.py'), ('node', 'node.py'), ('app', 'app.py'), ('browser', 'browser.py')])
app_chain, node_chain, os_chain, net_chain, vm_chain = (os.path.join(dirs[k], 'chain.jsonl') for k in ('app', 'node', 'os', 'net', 'vm'))
print('DNS serve before register (must refuse):', run([sys.executable, dns, 'serve', 'admit', 'requester']))
print('DNS register:', run([sys.executable, dns, 'register', FACED, 'combined crossing, DNS stage', 'combined-crossing']))
print('cloud summon:', run([sys.executable, cloud, 'summon', FACED, 'combined crossing, DNS stage']))
print('VM provision:', run([sys.executable, vm, 'provision', FACED, 'combined crossing, DNS stage']))
print('network link:', run([sys.executable, net, 'link', FACED, 'combined crossing, DNS stage']))
print('OS boot:', run([sys.executable, os_, 'boot', FACED, 'combined crossing, DNS stage']))
print('node genesis:', run([sys.executable, node, 'genesis', 'combined crossing, DNS stage']))
print('app invoke:', run([sys.executable, app, 'invoke', FACED, 'combined crossing, DNS stage']))
d = jrun([sys.executable, app, 'derive', FACED]); print('app derived face:', json.dumps(d['face']))
xid = d['face']['head'][:16]
print('browser open:', run([sys.executable, br, 'open', app_chain, 'combined crossing, DNS stage']))
print('browser request:', run([sys.executable, br, 'request', json.dumps({'crossing_id': xid, 'destination': 'SV-011/crossing'})]))
p = jrun([sys.executable, br, 'present', app_chain]); print('browser presents:', json.dumps(p['presentation']))
print('DNS submit:', run([sys.executable, dns, 'submit', json.dumps({'crossing_id': xid, 'name': 'combined-crossing'})]))
r = jrun([sys.executable, dns, 'resolve', FACED]); print('DNS resolution:', json.dumps(r['resolution']))
print('cloud submit:', run([sys.executable, cloud, 'submit', json.dumps({'crossing_id': xid, 'demand': 'place the combined crossing'})]))
print('cloud sense:', run([sys.executable, cloud, 'sense']))
print('VM submit:', run([sys.executable, vm, 'submit', json.dumps({'crossing_id': xid, 'demand': 'host the combined crossing'})]))
print('VM sense:', run([sys.executable, vm, 'sense']))
print('network submit:', run([sys.executable, net, 'submit', json.dumps({'crossing_id': xid, 'transmission': 'the combined crossing'})]))
print('network sense:', run([sys.executable, net, 'sense']))
print('OS submit:', run([sys.executable, os_, 'submit', json.dumps({'crossing_id': xid, 'work': 'host the combined crossing'})]))
print('app submit:', run([sys.executable, app, 'submit', json.dumps({'crossing_id': xid, 'act': 'presented by the browser'})]))
print('node ingress:', run([sys.executable, node, 'ingress', json.dumps({'crossing_id': xid, 'from_app': True})]))
print('node cross:', run([sys.executable, node, 'cross', 'admit', 'SV-011/crossing']))
print('app cross:', run([sys.executable, app, 'cross', 'admit', 'SV-011/crossing']))
print('browser navigate:', run([sys.executable, br, 'navigate', 'admit', 'SV-011/crossing']))
print('OS dispatch:', run([sys.executable, os_, 'dispatch', 'admit', 'SV-011/crossing', json.dumps({'crossing_id': xid, 'destination': 'SV-011/crossing'})]))
print('network transit:', run([sys.executable, net, 'transit', 'admit', 'SV-011/crossing', json.dumps({'crossing_id': xid, 'destination': 'SV-011/crossing'})]))
print('VM cross:', run([sys.executable, vm, 'cross', 'admit', 'SV-011/crossing', json.dumps({'crossing_id': xid, 'destination': 'SV-011/crossing'})]))
print('cloud place:', run([sys.executable, cloud, 'place', 'admit', 'SV-011/crossing', json.dumps({'crossing_id': xid, 'destination': 'SV-011/crossing'})]))
print('DNS serve:', run([sys.executable, dns, 'serve', 'admit', 'requester', json.dumps({'crossing_id': xid, 'name': 'combined-crossing'})]))
print('DNS drift (the bound record moves):', run([sys.executable, dns, 'drift', 'bound head advanced']))
r = jrun([sys.executable, dns, 'resolve', FACED]); print('DNS re-resolution:', json.dumps(r))
print('node standing:', run([sys.executable, node, 'claim', 'DNS-stage crossing stands']), run([sys.executable, node, 'standing']))
print('app standing:', run([sys.executable, app, 'claim', 'the faced record stands']), run([sys.executable, app, 'standing', FACED]))
print('browser standing:', run([sys.executable, br, 'claim', 'what it presents stands']), run([sys.executable, br, 'standing', app_chain]))
print('OS standing:', run([sys.executable, os_, 'claim', 'the hosted acts stand']), run([sys.executable, os_, 'standing', node_chain]))
print('network standing:', run([sys.executable, net, 'claim', 'what it carried stands']), run([sys.executable, net, 'standing', os_chain]))
print('VM standing:', run([sys.executable, vm, 'claim', 'the hosted acts stand']), run([sys.executable, vm, 'standing', net_chain]))
print('cloud standing:', run([sys.executable, cloud, 'claim', 'what it placed stands']), run([sys.executable, cloud, 'standing', vm_chain]))
print('DNS standing (by the record it names):', run([sys.executable, dns, 'claim', 'the named record stands']), run([sys.executable, dns, 'standing', FACED]))
print('browser close:', run([sys.executable, br, 'close']))
print('app release:', run([sys.executable, app, 'release']))
print('node release:', run([sys.executable, node, 'release']))
print('OS shutdown:', run([sys.executable, os_, 'shutdown']))
print('network unlink:', run([sys.executable, net, 'unlink']))
print('VM release:', run([sys.executable, vm, 'release', 'the act completes']))
print('cloud dissolve:', run([sys.executable, cloud, 'dissolve']))
print('DNS release:', run([sys.executable, dns, 'release']))
os.makedirs(os.path.join(HERE, 'crossings'), exist_ok=True)
for k, dst in [('node', 'node_chain.jsonl'), ('app', 'app_chain.jsonl'), ('browser', 'browser_chain.jsonl'), ('os', 'os_chain.jsonl'), ('net', 'network_chain.jsonl'), ('vm', 'vm_chain.jsonl'), ('cloud', 'cloud_chain.jsonl'), ('dns', 'dns_chain.jsonl')]:
    shutil.copy(os.path.join(dirs[k], 'chain.jsonl'), os.path.join(HERE, 'crossings', dst))
print('eight chains packaged to crossings/')
