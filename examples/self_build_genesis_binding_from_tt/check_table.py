#!/usr/bin/env python3
"""Check the genesis binding governing table GEN 01: the pinned digest
must recompute from the table body, and the seed rule must be complete
as data — exactly one genesis per KV build, a bifurcation binding the
three named fields, the branch identity derivation stated, the branch
first-prev rule stated, the verification rule a three-way conjunction,
and the branch roles exactly ASSISTANT and NODE. Standard library only."""
import json, hashlib, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
ok = True
def gate(name, good):
    global ok; ok &= bool(good); print(('PASS' if good else 'FAIL'), name)
t = json.load(open(os.path.join(HERE, 'binding_table_gen01.json')))
pin = t.get('table_digest', '')
body = {k: v for k, v in t.items() if k != 'table_digest'}
recomputed = 'sha256:' + hashlib.sha256(canon(body)).hexdigest()
gate(f'table digest recomputes ({recomputed})', recomputed == pin)
rule = t.get('seed_rule', {})
g = rule.get('genesis', {})
gate('exactly one genesis per KV build', g.get('count_per_kv_build') == 1)
gate('genesis is the trunk chain first entry, digest = its hash', 'first entry' in g.get('form', '') and 'hash' in g.get('digest', ''))
b = rule.get('bifurcation', {})
gate('bifurcation binds genesis digest, branch role, branch root', b.get('binds') == ['genesis_digest', 'branch_role', 'branch_root'])
gate('branch root is the branch chain first entry hash', 'first entry' in b.get('branch_root', ''))
bi = rule.get('branch_identity', {})
gate('branch identity is sha256(genesis_digest | branch_role)', bi.get('derivation', '').startswith('identity = sha256(genesis_digest | branch_role)'))
bg = rule.get('branch_genesis', {})
gate('branch first prev is the genesis digest, never GENESIS', 'genesis digest' in bg.get('first_prev', ''))
vr = rule.get('verification_rule', {})
gate('standing is the three-way conjunction', vr.get('standing') == 'branch replay MATCH AND bifurcation receipt recompute AND genesis equality')
gate('failed predicates are named', vr.get('failed_predicates') == ['GENESIS_MISMATCH', 'BIFURCATION_MISSING', 'BIFURCATION_RECOMPUTE'])
gate('branch roles are exactly ASSISTANT and NODE', t.get('branch_roles') == ['ASSISTANT', 'NODE'])
print('TABLE CONFORMANT' if ok else 'TABLE NON_CONFORMANT')
sys.exit(0 if ok else 1)
