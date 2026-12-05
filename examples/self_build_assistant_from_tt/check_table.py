#!/usr/bin/env python3
"""Check the Assistant governing table GEN 01: the pinned digest must
recompute from the table body, and the derivation rules must be complete
as data — a select, an ordered category rule list ending in a default,
item fields all derivable, standing defined as folds, and every act class
declaring whether it selects. Standard library only."""
import json, hashlib, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
ok = True
def gate(name, good):
    global ok; ok &= bool(good); print(('PASS' if good else 'FAIL'), name)
t = json.load(open(os.path.join(HERE, 'assistant_table_gen01.json')))
pin = t.get('table_digest', '')
body = {k: v for k, v in t.items() if k != 'table_digest'}
recomputed = 'sha256:' + hashlib.sha256(canon(body)).hexdigest()
gate(f'table digest recomputes ({recomputed})', recomputed == pin)
rules = t.get('derivation_rules', {})
sel = rules.get('entry_select', {})
gate('entry_select pins kind=receipt and side=assistant', sel.get('kind') == 'receipt' and sel.get('side') == 'assistant')
cr = rules.get('category_rules', [])
gate('category rules ordered with a default last', bool(cr) and cr[-1].get('when') == {} and [r['rule'] for r in cr] == list(range(1, len(cr) + 1)))
gate('category set is exactly blocked/report/work', {r['category'] for r in cr} == {'blocked', 'report', 'work'})
fields = rules.get('item_fields', [])
gate('item fields are the rundown line fields', fields == ['act_id', 'seq', 'ts', 'act_kind', 'category', 'headline'])
gate('headline is a fold (first present of summary, act_kind)', rules.get('headline_rule', {}).get('first_present') == ['summary', 'act_kind'])
st = rules.get('standing', {})
gate('standing is folds only (head_seq, new_count defined)', 'head_seq' in st and 'new_count' in st)
gate('output fields are kv_id/items/head_seq/new_count', rules.get('output_fields') == ['kv_id', 'items', 'head_seq', 'new_count'])
classes = t.get('act_classes', [])
gate('act classes declare selection (exactly one selects)', sum(1 for c in classes if c.get('selects')) == 1 and all('selects' in c for c in classes))
print('TABLE CONFORMANT' if ok else 'TABLE NON_CONFORMANT')
sys.exit(0 if ok else 1)
