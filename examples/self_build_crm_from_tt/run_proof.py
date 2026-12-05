#!/usr/bin/env python3
"""The CRM stage replay. It trusts nothing the driver computed:

- the intake is rechecked and the CRM regenerated from it, byte for
  byte, against the filed generated/crm.json;
- the suite self-check is run and must pass (every manifest member,
  the intake digest, the segment binding);
- the CompanyKV chain is replayed under the ecosystem hash grammar;
- every stage transition is re-judged against the generated table,
  and the one out-of-table attempt must stand REFUSED with its
  predicate named and the lead unmoved;
- the commission is recomputed from the INTAKE rule as data — the
  unit's rate and split read from the intake record, the arithmetic
  redone here — and must equal the receipted crossing, payout included;
- performance rows and due follow-ups are refolded from the chain
  alone (an independent fold, written here, not imported from the
  engine the driver used) and must equal the segment's derivations;
- the EOS answer's citations must be hashes of standing chain entries
  and its figures must recompute from the chain.

Verdict line: CRM STAGE REPLAY: MATCH / NON_MATCH.
Standard library only."""
import json, hashlib, os, subprocess, sys
from datetime import datetime, timedelta
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from generate_crm import generate
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
def entry_hash(seq, prev, payload): return hashlib.sha256(canon({'seq': seq, 'prev': prev, 'payload': payload})).hexdigest()
ok = True
def gate(name, good):
    global ok; ok &= bool(good); print(('PASS' if good else 'FAIL'), name)

intake = json.load(open(os.path.join(HERE, 'intake_gen01.json')))
crm_filed = open(os.path.join(HERE, 'generated', 'crm.json')).read()
seg = json.load(open(os.path.join(HERE, 'segment.json')))
entries = [json.loads(l) for l in open(os.path.join(HERE, 'crossings', 'companykv_chain.jsonl')) if l.strip()]

r = subprocess.run([sys.executable, os.path.join(HERE, 'check_intake.py')], capture_output=True, text=True)
gate('intake conformant (digest recomputes; answers complete as data)', r.returncode == 0 and 'INTAKE CONFORMANT' in r.stdout)
r = subprocess.run([sys.executable, os.path.join(HERE, 'self_check.py')], capture_output=True, text=True)
gate('suite self-check passes (manifest members; intake digest; segment binding)', r.returncode == 0 and 'SELF-CHECK PASS' in r.stdout)

crm = generate(intake)
gate('generation reproducible: CRM regenerated from the intake is byte-identical',
     json.dumps(crm, indent=1, sort_keys=True) + '\n' == crm_filed)
body = {k: v for k, v in crm.items() if k != 'crm_digest'}
gate('generated CRM digest recomputes', 'sha256:' + hashlib.sha256(canon(body)).hexdigest() == crm['crm_digest'])

prev, chain_ok = 'GENESIS', True
for i, e in enumerate(entries):
    if e['seq'] != i + 1 or e['prev'] != prev or entry_hash(e['seq'], e['prev'], e['payload']) != e['hash']:
        chain_ok = False
    prev = e['hash']
gate('CompanyKV chain replay MATCH', chain_ok and prev == seg['crossings']['head'])

gen_act = next(e['payload'] for e in entries if e['payload'].get('kind') == 'crm_generated')
gate('generation act on chain binds the intake digest and the CRM digest',
     gen_act['intake_digest'] == intake['intake_digest'] and gen_act['crm_digest'] == crm['crm_digest'])

pairs = {(p['from'], p['to']) for p in crm['transitions']}
def fold(entries):
    leads = {}
    for e in entries:
        p = e['payload']
        if p.get('kind') == 'lead_created':
            leads[p['lead']] = {'unit': p['unit'], 'agent': p['agent'], 'stage': 'new_lead',
                                'since': p['ts'], 'amount': None}
        elif p.get('kind') == 'stage_transition':
            leads[p['lead']].update(stage=p['to'], since=p['ts'])
            if p.get('amount_cents') is not None:
                leads[p['lead']]['amount'] = p['amount_cents']
    return leads
state, trans_ok = {}, True
for e in entries:
    p = e['payload']
    if p.get('kind') == 'lead_created':
        state[p['lead']] = 'new_lead'
    elif p.get('kind') == 'stage_transition':
        if state.get(p['lead']) != p['from'] or (p['from'], p['to']) not in pairs:
            trans_ok = False
        state[p['lead']] = p['to']
gate('every stage transition is admissible under the generated table', trans_ok)

ref = [e['payload'] for e in entries if e['payload'].get('kind') == 'transition_refused']
gate('out-of-table transition REFUSED with predicate TRANSITION_NOT_ADMISSIBLE, lead unmoved',
     len(ref) == 1 and ref[0]['predicate'] == 'TRANSITION_NOT_ADMISSIBLE'
     and (ref[0]['from'], ref[0]['to']) not in pairs and state.get(ref[0]['lead']) == ref[0]['from'])

cross = [e for e in entries if e['payload'].get('kind') == 'commission_crossing']
gate('exactly one commission crossing stands', len(cross) == 1)
cp = cross[0]['payload']
rule = next(u['commission'] for u in intake['business_units'] if u['id'] == cp['unit'])
total = cp['amount_cents'] * rule['rate_bps'] // 10000
agent_pay = total * rule['agent_bps'] // 10000
won = next(e for e in entries if e['payload'].get('kind') == 'stage_transition'
           and e['payload'].get('to') == 'won' and e['payload']['lead'] == cp['lead'])
gate('commission recomputed from the intake rule equals the receipted crossing',
     cp['rate_bps'] == rule['rate_bps'] and cp['agent_bps'] == rule['agent_bps']
     and cp['total_cents'] == total and cp['agent_payout_cents'] == agent_pay
     and cp['house_cents'] == total - agent_pay)
gate('the payout is the crossing\'s destination action (to the agent, at the recomputed figure)',
     cp['payout'] == {'to': cp['agent'], 'amount_cents': agent_pay, 'standing': 'PAID'})
gate('the crossing references the won entry it settles', cp['refs']['won_entry'] == won['hash'])

leads = fold(entries)
earned = {}
for e in entries:
    p = e['payload']
    if p.get('kind') == 'commission_crossing':
        earned[p['agent']] = earned.get(p['agent'], 0) + p['agent_payout_cents']
rows = []
for aid in sorted(crm['agents']):
    mine = [l for l in leads.values() if l['agent'] == aid]
    st = {}
    for l in mine:
        st[l['stage']] = st.get(l['stage'], 0) + 1
    rows.append({'agent': aid, 'leads': len(mine),
                 'won': sum(1 for l in mine if l['stage'] == 'won'),
                 'commission_earned_cents': earned.get(aid, 0), 'stages': st})
gate('performance rows refolded from the chain alone equal the segment\'s',
     rows == seg['derivations_at_query']['performance'])

q = datetime.strptime(seg['derivations_at_query']['query_ts'], '%Y-%m-%dT%H:%M:%SZ')
due = []
for lid in sorted(leads):
    l = leads[lid]
    days = crm['follow_up_cadence_days'].get(l['stage'])
    if days is None:
        continue
    at = datetime.strptime(l['since'], '%Y-%m-%dT%H:%M:%SZ') + timedelta(days=days)
    if at <= q:
        due.append({'lead': lid, 'stage': l['stage'], 'due_at': at.strftime('%Y-%m-%dT%H:%M:%SZ')})
gate('follow-ups due refolded from the chain + cadence rule equal the segment\'s',
     due == seg['derivations_at_query']['follow_ups_due'])

ans = next(e['payload'] for e in entries if e['payload'].get('kind') == 'eos_answer')
hashes = {e['hash'] for e in entries}
order = crm['stages']
expect = {'leads_at_or_after_proposal': sorted(lid for lid, l in leads.items()
                                               if l['stage'] in order and order.index(l['stage']) >= order.index('proposal')),
          'commission_paid_out_cents': sum(earned.values()),
          'paid_to': sorted(earned)}
gate('EOS answer citations are standing chain entries and its figures recompute from the chain',
     all(c in hashes for c in ans['citations']) and ans['answer'] == expect
     and ans['answer'] == seg['derivations_at_query']['eos_answer'])

rules = {(r['on_stage'], r['action']) for r in intake['automation_rules']}
autos = [e['payload'] for e in entries if e['payload'].get('kind') == 'automation']
firings = sum(1 for e in entries if e['payload'].get('kind') == 'stage_transition'
              and any(e['payload']['to'] == s for s, _ in rules))
gate('automation acts on chain are exactly the intake rules firing on their stages',
     len(autos) == firings and all((a['on_stage'], a['action']) in rules for a in autos))

print('CRM STAGE REPLAY: MATCH' if ok else 'CRM STAGE REPLAY: NON_MATCH')
sys.exit(0 if ok else 1)
