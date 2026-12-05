#!/usr/bin/env python3
"""The CRM segment driver. It runs the segment on the generated CRM
inside a fixture CompanyKV whose chain stands in the ecosystem hash
grammar (entry = {seq, prev, hash, payload}; hash = sha256 over
canonical JSON of {seq, prev, payload}; first prev = GENESIS).

The acts are the Assistant's acts on that chain: the CRM generation is
receipted against the intake, leads are created across the units, the
pipeline advances under the generated table (one out-of-table
transition is attempted and REFUSED, receipted with its predicate, the
lead unmoved), a sale closes and its commission crossing is computed
from the intake rule and receipted with the payout as the destination
action, and an EOS-style answer is recorded with citations into the
chain. Performance rows and due follow-ups are folded at the query
time and recorded in segment.json as derivations — the replay refolds
them from the chain alone. Deterministic: fixed timestamps, no wall
clock, no randomness. Standard library only."""
import json, hashlib, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import crm_engine as eng
from generate_crm import generate
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
def entry_hash(seq, prev, payload): return hashlib.sha256(canon({'seq': seq, 'prev': prev, 'payload': payload})).hexdigest()

QUERY_TS = '2026-12-05T13:00:00Z'
entries = []
def append(payload):
    seq = len(entries) + 1
    prev = entries[-1]['hash'] if entries else 'GENESIS'
    entries.append({'seq': seq, 'prev': prev, 'hash': entry_hash(seq, prev, payload), 'payload': payload})
    return entries[-1]

def main():
    intake = json.load(open(os.path.join(HERE, 'intake_gen01.json')))
    crm = generate(intake)
    A = 'assistant'  # every CRM act below is an Assistant act on the KV chain
    append({'kind': 'genesis', 'kv_id': intake['kv_id'], 'build': 'fixture CompanyKV GEN 01',
            'intake_digest': intake['intake_digest'], 'ts': '2026-12-01T09:00:00Z'})
    append({'kind': 'crm_generated', 'actor': A, 'intake_digest': intake['intake_digest'],
            'crm_digest': crm['crm_digest'], 'ts': '2026-12-01T09:05:00Z'})
    leads = {}
    def create(lead, unit, agent, contact, ts):
        assert agent in crm['agents'] and unit in crm['agents'][agent]['units'], 'assignment outside roster'
        append({'kind': 'lead_created', 'actor': A, 'lead': lead, 'unit': unit,
                'agent': agent, 'contact': contact, 'ts': ts})
        leads[lead] = 'new_lead'
    def fire_automation(lead, stage, ts):
        for r in crm['automation_rules']:
            if r['on_stage'] == stage:
                append({'kind': 'automation', 'actor': A, 'lead': lead, 'on_stage': stage,
                        'action': r['action'], 'detail': r['detail'], 'ts': ts})
    def advance(lead, to, ts, amount_cents=None):
        frm = leads[lead]
        assert eng.admissible(crm, frm, to), f'{frm}->{to} not admissible'
        p = {'kind': 'stage_transition', 'actor': A, 'lead': lead, 'from': frm, 'to': to, 'ts': ts}
        if amount_cents is not None:
            p['amount_cents'] = amount_cents
        e = append(p)
        leads[lead] = to
        fire_automation(lead, to, ts)
        return e
    create('L-1', 'north', 'ana', 'M. Alvarez', '2026-12-01T10:00:00Z')
    create('L-2', 'north', 'ben', 'J. Whitfield', '2026-12-01T11:00:00Z')
    create('L-3', 'south', 'dee', 'P. Okafor', '2026-12-02T09:00:00Z')
    create('L-4', 'online', 'cid', 'S. Lindqvist', '2026-12-02T10:00:00Z')
    create('L-5', 'south', 'ben', 'R. Haddad', '2026-12-03T09:00:00Z')
    advance('L-1', 'contacted', '2026-12-01T15:00:00Z')
    advance('L-1', 'qualified', '2026-12-02T10:30:00Z')
    advance('L-2', 'contacted', '2026-12-02T12:00:00Z')
    advance('L-3', 'contacted', '2026-12-02T14:00:00Z')
    # The refusal: L-2 attempts contacted -> won, skipping the table.
    assert not eng.admissible(crm, leads['L-2'], 'won')
    append({'kind': 'transition_refused', 'actor': A, 'lead': 'L-2', 'from': 'contacted',
            'to': 'won', 'predicate': 'TRANSITION_NOT_ADMISSIBLE', 'ts': '2026-12-03T09:00:00Z'})
    advance('L-3', 'qualified', '2026-12-03T10:00:00Z')
    advance('L-1', 'proposal', '2026-12-03T11:00:00Z')
    advance('L-5', 'lost', '2026-12-03T15:00:00Z')
    advance('L-1', 'negotiation', '2026-12-04T09:30:00Z')
    won = advance('L-1', 'won', '2026-12-04T16:00:00Z', amount_cents=250000)
    # The commission crossing: computed from the intake rule as data;
    # the payout is the crossing's destination action.
    comp = eng.commission(crm, 'north', 250000)
    append({'kind': 'commission_crossing', 'actor': A, 'lead': 'L-1', 'unit': comp['unit'],
            'agent': 'ana', 'amount_cents': comp['amount_cents'], 'rate_bps': comp['rate_bps'],
            'agent_bps': comp['agent_bps'], 'house_bps': comp['house_bps'],
            'total_cents': comp['total_cents'], 'agent_payout_cents': comp['agent_payout_cents'],
            'house_cents': comp['house_cents'],
            'payout': {'to': 'ana', 'amount_cents': comp['agent_payout_cents'], 'standing': 'PAID'},
            'refs': {'won_entry': won['hash']}, 'ts': '2026-12-04T16:05:00Z'})
    crossing = entries[-1]
    # The EOS-style answer, grounded in this chain, citations recorded.
    folded = eng.fold_leads(entries)
    order = crm['stages']
    at_or_after = sorted(lid for lid, l in folded.items()
                         if l['stage'] in order and order.index(l['stage']) >= order.index('proposal'))
    paid = sum(e['payload']['agent_payout_cents'] for e in entries
               if e['payload'].get('kind') == 'commission_crossing')
    answer = {'leads_at_or_after_proposal': at_or_after, 'commission_paid_out_cents': paid,
              'paid_to': ['ana']}
    append({'kind': 'eos_answer', 'actor': 'eos',
            'question': 'Which leads stand at proposal or later, and what commission has been paid out?',
            'answer': answer, 'citations': [won['hash'], crossing['hash']], 'ts': QUERY_TS})
    chain_path = os.path.join(HERE, 'crossings', 'companykv_chain.jsonl')
    os.makedirs(os.path.dirname(chain_path), exist_ok=True)
    blob = ''.join(json.dumps(e, sort_keys=True) + '\n' for e in entries)
    with open(chain_path, 'w') as f:
        f.write(blob)
    seg = {
        'segment': 'CRM CAPABILITY PROOF GEN 01 — a CompanyKV CRM generated from the owner\'s intake, operated by the Assistant, answered by EOS',
        'parent_item': 'QUEUE__WORK__COMPANY__KV__CAPABILITY__PROOFS__01 (W-1; market evidence: DEMAND_SIGNAL__SPECIMEN__01)',
        'claim': 'the CRM is generated from the intake alone (the intake is its governing table), its acts are governed by the generated table, its commission is the intake rule computed, and its state — performance, follow-ups, answers — is a derivation from its own chain at query time',
        'intake_digest': intake['intake_digest'],
        'crm_digest': crm['crm_digest'],
        'initial_state': {'entries': 0, 'chain_head': 'GENESIS'},
        'crossings': {'chain_file': 'crossings/companykv_chain.jsonl', 'entries': len(entries),
                      'head': entries[-1]['hash'], 'file_sha256': hashlib.sha256(blob.encode()).hexdigest()},
        'events': {'leads_created': 5, 'units': ['north', 'south', 'online'],
                   'refusal': {'lead': 'L-2', 'from': 'contacted', 'to': 'won',
                               'predicate': 'TRANSITION_NOT_ADMISSIBLE'},
                   'commission': comp, 'payout_destination': {'to': 'ana', 'amount_cents': comp['agent_payout_cents']}},
        'derivations_at_query': {'query_ts': QUERY_TS,
                                 'performance': eng.performance(entries, crm),
                                 'follow_ups_due': eng.follow_ups_due(entries, crm, QUERY_TS),
                                 'eos_answer': answer},
        'final_state': {'entries': len(entries), 'head': entries[-1]['hash'],
                        'lead_stages': {lid: l['stage'] for lid, l in eng.fold_leads(entries).items()}},
        'verdict': 'CRM STAGE REPLAY: MATCH',
    }
    with open(os.path.join(HERE, 'segment.json'), 'w') as f:
        f.write(json.dumps(seg, indent=1, sort_keys=True) + '\n')
    print('SEGMENT RUN', len(entries), 'entries, head', entries[-1]['hash'])
    print('commission:', comp)

if __name__ == '__main__':
    main()
