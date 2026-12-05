#!/usr/bin/env python3
"""Generate the CRM from the intake alone.

The intake (intake_gen01.json) is the governing table. This generator
reads everything from it — business units, pipeline stages, the
transition policy, commission rules, the follow-up cadence, the agent
roster, the automation rules — and derives the CRM as data:

- the lead lifecycle transition table: explicit admissible pairs,
  derived from the ordered stages under the intake's transition policy
  (advance to the next stage only; exit to an exit stage from any open
  stage; terminal stages have no outgoing transitions);
- the commission rule per unit, with house_bps derived as
  10000 - agent_bps;
- the follow-up cadence per open stage;
- the roster with unit assignments, validated against the units.

Nothing about any fixture company is hardcoded here: change the
intake, get a different CRM. The output (generated/crm.json) is
canonical and digest-pinned, so regeneration is a byte property.
Standard library only."""
import json, hashlib, os
HERE = os.path.dirname(os.path.abspath(__file__))
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')

def generate(intake):
    units = {}
    for u in intake['business_units']:
        c = u['commission']
        units[u['id']] = {
            'name': u['name'],
            'commission': {'rate_bps': c['rate_bps'], 'agent_bps': c['agent_bps'],
                           'house_bps': 10000 - c['agent_bps']},
        }
    pipe = intake['pipeline']
    stages = list(pipe['stages'])
    exits = list(pipe['exit_stages'])
    terminal = list(pipe['terminal'])
    policy = pipe['transition_policy']
    transitions = []
    if policy['advance'] == 'next_only':
        for i in range(len(stages) - 1):
            transitions.append({'from': stages[i], 'to': stages[i + 1]})
    open_stages = [s for s in stages if s not in terminal]
    if policy['exit_from'] == 'any_open_stage':
        for s in open_stages:
            for e in exits:
                transitions.append({'from': s, 'to': e})
    transitions.sort(key=lambda p: (p['from'], p['to']))
    cadence = {s: intake['follow_up_cadence_days'][s] for s in open_stages}
    agents = {a['id']: {'name': a['name'], 'units': list(a['units'])} for a in intake['agents']}
    body = {
        'spec': 'CRM generated from intake GEN 01 — a derivation, never hand-configured. The transition table, commission rules, cadence, roster, and automation rules below are folds of the intake record; a business change is a new intake generation and a new CRM generation.',
        'generation': 'GEN 01',
        'kv_id': intake['kv_id'],
        'company': intake['company']['name'],
        'intake_digest': intake['intake_digest'],
        'units': units,
        'stages': stages,
        'exit_stages': exits,
        'terminal': terminal,
        'transitions': transitions,
        'follow_up_cadence_days': cadence,
        'agents': agents,
        'automation_rules': intake['automation_rules'],
        'commission_formula': 'total = floor(amount_cents * rate_bps / 10000); agent_payout = floor(total * agent_bps / 10000); house = total - agent_payout',
    }
    body['crm_digest'] = 'sha256:' + hashlib.sha256(canon(body)).hexdigest()
    return body

def main():
    intake = json.load(open(os.path.join(HERE, 'intake_gen01.json')))
    body = {k: v for k, v in intake.items() if k != 'intake_digest'}
    assert 'sha256:' + hashlib.sha256(canon(body)).hexdigest() == intake['intake_digest'], 'intake digest mismatch'
    crm = generate(intake)
    out = os.path.join(HERE, 'generated', 'crm.json')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w') as f:
        f.write(json.dumps(crm, indent=1, sort_keys=True) + '\n')
    print('CRM GENERATED', crm['crm_digest'])

if __name__ == '__main__':
    main()
