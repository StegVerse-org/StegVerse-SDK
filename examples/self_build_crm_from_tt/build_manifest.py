#!/usr/bin/env python3
"""Build MANIFEST__GEN01.json: every suite member named with its size
and SHA-256, under the ProjectID / funding spine. Run after the
segment has been generated; the manifest does not name itself.
Standard library only."""
import json, hashlib, os
HERE = os.path.dirname(os.path.abspath(__file__))
MEMBERS = ['README.md', 'demo.md', 'FUNDING__STATEMENT.md', 'intake_gen01.json',
           'check_intake.py', 'generate_crm.py', 'crm_engine.py', 'run_segment.py',
           'run_proof.py', 'self_check.py', 'build_manifest.py', 'expected_result.json',
           'generated/crm.json', 'crossings/companykv_chain.jsonl', 'segment.json']
members = []
for rel in sorted(MEMBERS):
    blob = open(os.path.join(HERE, rel), 'rb').read()
    members.append({'path': rel, 'size': len(blob), 'sha256': hashlib.sha256(blob).hexdigest()})
man = {'package': 'CRM CAPABILITY PROOF (CompanyKV CRM, W-1)', 'generation': 'GEN 01',
       'project_id': 'COMPANY-KV-CRM-001',
       'funded': 'StegVerse ecosystem build (internal fixture proof; no external or customer funds)',
       'members': members}
with open(os.path.join(HERE, 'MANIFEST__GEN01.json'), 'w') as f:
    f.write(json.dumps(man, indent=1, sort_keys=True) + '\n')
print('MANIFEST BUILT', len(members), 'members')
