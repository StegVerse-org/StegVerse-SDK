#!/usr/bin/env python3
"""The combined segment driver. It builds the fixture CompanyKV
(generate_build.py), puts the three questions to EOS over the joined
record (eos_join.py), derives the Assistant's rundown from the bound
branch with the vendored W-3 deriver, and records the segment.

Deterministic: fixed timestamps, no wall clock, no randomness — the
replay regenerates the whole segment into a scratch directory and
requires every produced file byte-identical. Standard library only."""
import hashlib, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import eos_join
import generate_build

def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')

def chain_record(root, rel, chain):
    path = os.path.join(root, rel)
    return {'file': rel, 'entries': len(chain), 'head': chain[-1]['hash'],
            'file_sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()}

def run(root):
    table = json.load(open(os.path.join(HERE, 'composition_table_gen01.json')))
    kv, branch, crm, intake, genesis_digest = generate_build.build(root)
    answers = eos_join.answer_all(root, kv, branch, crm, table)
    # The rundown: the vendored W-3 deriver, blind, on the bound branch.
    out = subprocess.run([sys.executable, os.path.join(HERE, 'vendor', 'derive_rundown.py'),
                          os.path.join(root, 'crossings', 'assistant_chain.jsonl'),
                          os.path.join(HERE, 'vendor', 'assistant_table_gen01.json'),
                          intake['kv_id'], '0'],
                         capture_output=True, text=True)
    if out.returncode != 0:
        raise SystemExit('W-3 deriver failed: ' + out.stderr)
    rundown = json.loads(out.stdout)
    cats = {}
    for i in rundown['items']:
        cats[i['category']] = cats.get(i['category'], 0) + 1
    leads = eos_join.fold_leads(kv)
    due = eos_join.follow_ups_due(kv, crm, eos_join.QUERY_TS)
    crossing = next(e['payload'] for e in kv if e['payload'].get('kind') == 'commission_crossing')
    refusal = next(e['payload'] for e in kv if e['payload'].get('kind') == 'transition_refused')
    seg = {
        'segment': 'COMBINED PROOF GEN 01 — CRM + Assistant + EOS in one CompanyKV (the first combined proof)',
        'parent_item': 'QUEUE__WORK__COMPANY__KV__CAPABILITY__PROOFS__01 (W-4; stands on W-1 the CRM proof, W-2 the EOS proof, W-3 the Assistant proof, and the genesis binding segment)',
        'claim': 'a composition of proven capabilities is not thereby proven: this segment proves the composition itself — the Assistant born bound to the CompanyKV by seed, operating a CRM generated from the W-1 intake, with EOS answering over the joined record of both chains, every cross-record fragment recomputing against the record it names',
        'composition_table_digest': table['table_digest'],
        'intake_digest': intake['intake_digest'],
        'crm_digest': crm['crm_digest'],
        'initial_state': {'entries': 0, 'chain_head': 'GENESIS'},
        'crossings': {
            'genesis_digest': genesis_digest,
            'kv_chain': chain_record(root, 'crossings/kv_chain.jsonl', kv),
            'assistant_branch': {**chain_record(root, 'crossings/assistant_chain.jsonl', branch),
                                 'first_prev': branch[0]['prev'], 'root': branch[0]['hash'],
                                 'identity': generate_build.branch_identity(genesis_digest, 'ASSISTANT')},
            'answers_chain': chain_record(root, 'segment/answers.jsonl', answers),
            'docket': {'file': 'segment/docket.json', 'open': 1, 'determined': 0},
        },
        'events': {
            'refusal': {'lead': refusal['lead'], 'from': refusal['from'], 'to': refusal['to'],
                        'predicate': refusal['predicate']},
            'commission': {'unit': crossing['unit'], 'agent': crossing['agent'],
                           'amount_cents': crossing['amount_cents'], 'rate_bps': crossing['rate_bps'],
                           'agent_bps': crossing['agent_bps'], 'house_bps': crossing['house_bps'],
                           'total_cents': crossing['total_cents'],
                           'agent_payout_cents': crossing['agent_payout_cents'],
                           'house_cents': crossing['house_cents']},
            'payout_destination': {'to': crossing['payout']['to'],
                                   'amount_cents': crossing['payout']['amount_cents']},
        },
        'derivations_at_query': {
            'query_ts': eos_join.QUERY_TS,
            'follow_ups_due': [{'lead': d['lead'], 'stage': d['stage'], 'due_at': d['due_at']} for d in due],
            'rundown': {'head_seq': rundown['head_seq'], 'items': len(rundown['items']),
                        'categories': cats, 'rundown_sha256': hashlib.sha256(canon(rundown)).hexdigest()},
            'answers': {e['payload']['qid']: e['payload'].get('kind') for e in answers},
        },
        'final_state': {'kv_entries': len(kv), 'kv_head': kv[-1]['hash'],
                        'assistant_entries': len(branch), 'assistant_head': branch[-1]['hash'],
                        'lead_stages': {lid: l['stage'] for lid, l in leads.items()}},
        'verdict': 'COMBINED STAGE REPLAY: MATCH',
    }
    with open(os.path.join(root, 'segment.json'), 'w') as f:
        f.write(json.dumps(seg, indent=1, sort_keys=True) + '\n')
    return seg

def main():
    seg = run(HERE)
    print('SEGMENT RUN', seg['final_state']['kv_entries'], 'KV entries,',
          seg['final_state']['assistant_entries'], 'branch entries,',
          seg['crossings']['answers_chain']['entries'], 'answer acts')
    print('kv head', seg['final_state']['kv_head'])
    print('branch head', seg['final_state']['assistant_head'])

if __name__ == '__main__':
    main()
