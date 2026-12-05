#!/usr/bin/env python3
"""The suite self-check. Verifies every member named in
MANIFEST__GEN01.json by size and SHA-256, and FAILS if:

- any member is missing or mismatched;
- the intake digest does not recompute from intake_gen01.json, or the
  segment does not carry that same digest;
- the generator or the segment is absent (they are members, and are
  also named here because the suite stands on them);
- the manifest or the README lacks the ProjectID / FUNDED spine.

Prints SELF-CHECK PASS only when all of it holds. Standard library
only."""
import json, hashlib, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
ok = True
def gate(name, good):
    global ok; ok &= bool(good); print(('PASS' if good else 'FAIL'), name)

man_path = os.path.join(HERE, 'MANIFEST__GEN01.json')
gate('manifest present', os.path.exists(man_path))
man = json.load(open(man_path)) if os.path.exists(man_path) else {'members': []}
gate('manifest carries ProjectID and FUNDED lines', bool(man.get('project_id')) and bool(man.get('funded')))
readme = open(os.path.join(HERE, 'README.md')).read() if os.path.exists(os.path.join(HERE, 'README.md')) else ''
gate('README carries ProjectID and FUNDED lines', 'ProjectID' in readme and 'FUNDED' in readme)
for m in man['members']:
    p = os.path.join(HERE, m['path'])
    if not os.path.exists(p):
        gate(f"member {m['path']} present", False)
        continue
    blob = open(p, 'rb').read()
    gate(f"member {m['path']} verifies (size + sha256)",
         len(blob) == m['size'] and hashlib.sha256(blob).hexdigest() == m['sha256'])
paths = {m['path'] for m in man['members']}
gate('the generator is a suite member', 'generate_crm.py' in paths)
gate('the segment is a suite member', 'segment.json' in paths and 'crossings/companykv_chain.jsonl' in paths)
intake = json.load(open(os.path.join(HERE, 'intake_gen01.json')))
body = {k: v for k, v in intake.items() if k != 'intake_digest'}
recomputed = 'sha256:' + hashlib.sha256(canon(body)).hexdigest()
gate('intake digest recomputes', recomputed == intake['intake_digest'])
seg = json.load(open(os.path.join(HERE, 'segment.json')))
gate('segment carries the intake digest', seg.get('intake_digest') == intake['intake_digest'])
print('SELF-CHECK PASS' if ok else 'SELF-CHECK FAIL')
sys.exit(0 if ok else 1)
