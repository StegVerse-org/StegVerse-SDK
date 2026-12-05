#!/usr/bin/env python3
"""Check the contacts genesis governing table GEN 01: the pinned
digest must recompute from the table body, and the two claims must be
complete as data — the shipped register naming both capabilities, the
requirement rule binding a capability genesis to the requiring act and
the KV genesis, the contacts derivation rule covering all five
communication forms, the escalation predicate stated mechanically,
the CRM genesis bound to the contacts genesis, the inheritance rule
with its lead and intake derivations, and the standing CRM forms the
derived intake draws on. Standard library only."""
import json, hashlib, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
ok = True
def gate(name, good):
    global ok; ok &= bool(good); print(('PASS' if good else 'FAIL'), name)
t = json.load(open(os.path.join(HERE, 'capability_table_gen01.json')))
pin = t.get('table_digest', '')
body = {k: v for k, v in t.items() if k != 'table_digest'}
recomputed = 'sha256:' + hashlib.sha256(canon(body)).hexdigest()
gate(f'table digest recomputes ({recomputed})', recomputed == pin)
reg = t.get('shipped_capabilities', [])
gate('shipped register is exactly BUSINESS_CONTACTS then INVOICING (the bystander)',
     [c.get('id') for c in reg] == ['BUSINESS_CONTACTS', 'INVOICING'])
rr = t.get('requirement_rule', {})
gate('requirement rule: the genesis is generated at the moment of the requiring act',
     'at the moment of the act' in rr.get('form', ''))
gate('capability genesis binds to the KV genesis and cites the requiring act',
     'first prev = the KV genesis digest' in rr.get('genesis_binding', '')
     and 'entry_hash' in rr.get('genesis_binding', ''))
gate('unrequired capability stands as nothing: no chain, no cost, no residue',
     'no chain, no cost, no residue' in rr.get('unrequired', ''))
dr = t.get('contacts_derivation_rule', {}).get('crossing_forms', {})
gate('derivation rule covers exactly the five communication forms',
     sorted(dr) == ['invoice', 'message', 'order', 'payable', 'referral'])
gate('every form states what it contributes', all(dr[f].get('contributes') for f in dr))
gate('primary context is the first crossing context',
     'first crossing' in t['contacts_derivation_rule'].get('primary_context', ''))
ep = t.get('escalation_predicate', {})
gate('escalation predicate is mechanical: first act-disposition order/invoice/payable',
     "payload.disposition == 'act'" in ep.get('mechanical', '')
     and '{order, invoice, payable}' in ep.get('mechanical', '')
     and 'first' in ep.get('mechanical', ''))
gate('fact crossings never trigger, however large', 'never trigger' in ep.get('non_triggers', ''))
cb = t.get('crm_genesis_binding', {})
gate('CRM genesis binds to the contacts genesis, NOT the KV genesis',
     'contacts genesis digest' in cb.get('bound_to', '') and 'NOT the KV genesis' in cb.get('bound_to', ''))
gate('CRM genesis cites trigger and inherited state digest',
     'escalation_trigger' in str(cb.get('genesis_payload_cites', []))
     and 'inherited_state_digest' in str(cb.get('genesis_payload_cites', [])))
ir = t.get('inheritance_rule', {})
gate('inheritance: one lead per contact, unit = primary context, agent = owner, stage contacted',
     all(s in ir.get('lead_derivation', '') for s in ['one lead per contact', 'primary context', 'owner', "'contacted'"]))
gate('intake derives from the accumulated record and is digest-pinned',
     'derived from the accumulated record' in ir.get('intake_derivation', '')
     and 'digest-pinned' in ir.get('intake_derivation', ''))
sf = t.get('crm_standing_forms', {})
gate('standing forms carry the W-1 pipeline, cadence, commission defaults, automation',
     sf.get('pipeline', {}).get('stages') == ['new_lead', 'contacted', 'qualified', 'proposal', 'negotiation', 'won']
     and sf.get('commission_defaults', {}).get('rate_bps') == 1000
     and len(sf.get('follow_up_cadence_days', {})) == 5
     and len(sf.get('automation_rules', [])) == 2)
print('TABLE CONFORMANT' if ok else 'TABLE NON_CONFORMANT')
sys.exit(0 if ok else 1)
