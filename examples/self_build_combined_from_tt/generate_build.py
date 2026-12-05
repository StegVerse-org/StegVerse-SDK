#!/usr/bin/env python3
"""Generate the fixture CompanyKV build for the combined proof.

One build, one genesis, two records:

- the KV/CRM chain (the trunk): the genesis receipt, the bifurcation
  receipt binding the Assistant branch, the crm_generated act, and the
  CRM state acts the Assistant performs on it (the W-1 segment's
  shape: leads across the units, governed transitions, one refusal,
  the sale and its commission crossing);
- the Assistant branch: born from the genesis (first prev = the
  genesis digest, never the string GENESIS), carrying a BIRTH receipt,
  one W-3 mirror receipt per CRM state act (each naming the KV entry
  it performs in refs.kv_entry), and the Assistant's working act — the
  follow_up taken in response to the derived due set, receipted on the
  branch alone and citing the KV entry that grounds the obligation.

The CRM is generated from the W-1 intake by the vendored W-1
generator (vendor/generate_crm.py, byte-identical); admissibility and
the commission come from the vendored W-1 engine. Deterministic:
fixed timestamps, no randomness, no wall clock — regeneration is a
byte property. Chain grammar (the ecosystem hash rule): entry =
{seq, prev, hash, payload}; hash = sha256 over canonical JSON of
{seq, prev, payload} (sorted keys, separators (',',':'),
ensure_ascii=False); the trunk's first prev = GENESIS; the branch's
first prev = the genesis digest. Standard library only."""
import hashlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
VENDOR = os.path.join(HERE, 'vendor')
sys.path.insert(0, VENDOR)
import crm_engine as eng
from generate_crm import generate

def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
def entry_hash(seq, prev, payload): return hashlib.sha256(canon({'seq': seq, 'prev': prev, 'payload': payload})).hexdigest()
def branch_identity(genesis_digest, role):
    return hashlib.sha256((genesis_digest + '|' + role).encode('utf-8')).hexdigest()

GENESIS_TS = '2026-12-01T09:00:00Z'

def build(root):
    """Build the fixture into root (crossings/ and generated/).
    Returns (kv, branch, crm, intake, genesis_digest)."""
    intake = json.load(open(os.path.join(VENDOR, 'intake_gen01.json')))
    crm = generate(intake)
    os.makedirs(os.path.join(root, 'generated'), exist_ok=True)
    with open(os.path.join(root, 'generated', 'crm.json'), 'w') as f:
        f.write(json.dumps(crm, indent=1, sort_keys=True) + '\n')

    genesis_payload = {'kind': 'genesis', 'kv_id': intake['kv_id'],
                       'build': 'fixture CompanyKV build GEN 01 (combined)',
                       'seed': 'fixture-companykv/genesis/gen01',
                       'intake_digest': intake['intake_digest'], 'ts': GENESIS_TS}
    genesis_digest = entry_hash(1, 'GENESIS', genesis_payload)
    identity = branch_identity(genesis_digest, 'ASSISTANT')

    kv, branch = [], []
    def kv_append(payload):
        seq = len(kv) + 1
        prev = kv[-1]['hash'] if kv else 'GENESIS'
        kv.append({'seq': seq, 'prev': prev, 'hash': entry_hash(seq, prev, payload), 'payload': payload})
        return kv[-1]
    def branch_append(payload):
        seq = len(branch) + 1
        prev = branch[-1]['hash'] if branch else genesis_digest
        branch.append({'seq': seq, 'prev': prev, 'hash': entry_hash(seq, prev, payload), 'payload': payload})
        return branch[-1]
    def receipt(act_id, act_kind, ts, summary, refs):
        return {'kind': 'receipt', 'side': 'assistant', 'act_id': act_id,
                'act_kind': act_kind, 'ts': ts, 'summary': summary, 'refs': refs}
    def mirror(kv_entry, act_id, act_kind, summary, extra_refs=None):
        refs = {'kv_entry': kv_entry['hash']}
        if extra_refs: refs.update(extra_refs)
        return branch_append(receipt(act_id, act_kind, kv_entry['payload']['ts'], summary, refs))

    # The branch is rooted first: its root depends only on the genesis
    # and its first act, so the bifurcation receipt is not circular.
    branch_append(receipt('BIRTH', 'birth', '2026-12-01T09:01:00Z',
                          'Assistant born bound to fixture-companykv by seed: genesis bifurcated and bound',
                          {'genesis': genesis_digest, 'identity': identity}))
    kv_append(genesis_payload)
    kv_append({'kind': 'bifurcation', 'branch': 'ASSISTANT', 'genesis': genesis_digest,
               'branch_root': branch[0]['hash'], 'branch_identity': identity,
               'ts': '2026-12-01T09:01:00Z'})
    A = 'assistant'
    e = kv_append({'kind': 'crm_generated', 'actor': A, 'intake_digest': intake['intake_digest'],
                   'crm_digest': crm['crm_digest'], 'ts': '2026-12-01T09:05:00Z'})
    mirror(e, 'CRM-GEN', 'generation', 'CRM generated from the owner intake (intake digest bound on the KV chain)')

    leads = {}
    stage_entry = {}  # lead -> hash of the KV entry that set its current stage
    def create(lead, unit, agent, contact, ts):
        assert agent in crm['agents'] and unit in crm['agents'][agent]['units'], 'assignment outside roster'
        e = kv_append({'kind': 'lead_created', 'actor': A, 'lead': lead, 'unit': unit,
                       'agent': agent, 'contact': contact, 'ts': ts})
        leads[lead] = 'new_lead'; stage_entry[lead] = e['hash']
        mirror(e, lead, 'lead_work', f'Lead {lead} created in {crm["units"][unit]["name"]} for {agent}')
    def fire_automation(lead, stage, ts):
        for r in crm['automation_rules']:
            if r['on_stage'] == stage:
                e = kv_append({'kind': 'automation', 'actor': A, 'lead': lead, 'on_stage': stage,
                               'action': r['action'], 'detail': r['detail'], 'ts': ts})
                kind = 'follow_up' if r['action'] == 'enqueue_follow_up' else 'onboarding'
                mirror(e, lead, kind, f'Automation on {lead} reaching {stage}: {r["action"]}')
    def advance(lead, to, ts, amount_cents=None):
        frm = leads[lead]
        assert eng.admissible(crm, frm, to), f'{frm}->{to} not admissible'
        p = {'kind': 'stage_transition', 'actor': A, 'lead': lead, 'from': frm, 'to': to, 'ts': ts}
        if amount_cents is not None:
            p['amount_cents'] = amount_cents
        e = kv_append(p)
        leads[lead] = to; stage_entry[lead] = e['hash']
        mirror(e, lead, 'stage_work', f'{lead} advanced {frm} -> {to}')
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
    e = kv_append({'kind': 'transition_refused', 'actor': A, 'lead': 'L-2', 'from': 'contacted',
                   'to': 'won', 'predicate': 'TRANSITION_NOT_ADMISSIBLE', 'ts': '2026-12-03T09:00:00Z'})
    mirror(e, 'L-2', 'stage_refused', 'L-2 stage move contacted -> won refused: TRANSITION_NOT_ADMISSIBLE')
    advance('L-3', 'qualified', '2026-12-03T10:00:00Z')
    advance('L-1', 'proposal', '2026-12-03T11:00:00Z')
    advance('L-5', 'lost', '2026-12-03T15:00:00Z')
    advance('L-1', 'negotiation', '2026-12-04T09:30:00Z')
    won = advance('L-1', 'won', '2026-12-04T16:00:00Z', amount_cents=250000)
    # The commission crossing: computed from the intake rule as data;
    # the payout is the crossing's destination action.
    comp = eng.commission(crm, 'north', 250000)
    e = kv_append({'kind': 'commission_crossing', 'actor': A, 'lead': 'L-1', 'unit': comp['unit'],
                   'agent': 'ana', 'amount_cents': comp['amount_cents'], 'rate_bps': comp['rate_bps'],
                   'agent_bps': comp['agent_bps'], 'house_bps': comp['house_bps'],
                   'total_cents': comp['total_cents'], 'agent_payout_cents': comp['agent_payout_cents'],
                   'house_cents': comp['house_cents'],
                   'payout': {'to': 'ana', 'amount_cents': comp['agent_payout_cents'], 'standing': 'PAID'},
                   'refs': {'won_entry': won['hash']}, 'ts': '2026-12-04T16:05:00Z'})
    mirror(e, 'L-1', 'crossing', 'Commission crossing for L-1: payout to ana is the destination action',
           {'won_entry': won['hash']})
    # The Assistant's working act: the follow-up the derived due set
    # calls for on L-2 (contacted 2026-12-02T12:00, cadence 3 days,
    # due 2026-12-05T12:00). Receipted on the branch alone, citing the
    # KV entry that grounds the obligation.
    branch_append(receipt('L-2', 'follow_up', '2026-12-05T13:30:00Z',
                          'Follow-up sent to J. Whitfield (L-2): the qualification pack and the follow-up call, answering the derived due follow-up',
                          {'lead': 'L-2', 'due_entry': stage_entry['L-2']}))

    os.makedirs(os.path.join(root, 'crossings'), exist_ok=True)
    for name, chain in [('kv_chain.jsonl', kv), ('assistant_chain.jsonl', branch)]:
        with open(os.path.join(root, 'crossings', name), 'w') as f:
            for en in chain:
                f.write(canon(en).decode('utf-8') + '\n')
    return kv, branch, crm, intake, genesis_digest

def main():
    kv, branch, crm, intake, genesis_digest = build(HERE)
    print(f"wrote crossings/kv_chain.jsonl: {len(kv)} entries, head {kv[-1]['hash']}")
    print(f"wrote crossings/assistant_chain.jsonl: {len(branch)} entries, head {branch[-1]['hash']}")
    print(f"genesis digest {genesis_digest}")
    print(f"crm digest {crm['crm_digest']}")

if __name__ == '__main__':
    main()
