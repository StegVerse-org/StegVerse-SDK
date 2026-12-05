#!/usr/bin/env python3
"""The combined stage replay. It verifies the composition-specific
properties — the ones no single part's proof covers:

- the seed binding IN SITU: the Assistant branch operating this CRM
  is the branch born of this KV's genesis (branch replay +
  bifurcation recompute + genesis equality);
- the mirrors: every CRM state act on the KV chain is performed by
  exactly one branch receipt naming it, so the two records describe
  one operation, not two;
- the rundown over the combined work, re-derived blind by the
  vendored W-3 deriver from the bound branch;
- cross-record citation: every fragment of every EOS answer
  recomputes against the record it names, and the compositional
  answer (Q-B) demonstrably spans both records — the control withholds
  each record in turn and shows the answer cannot be grounded;
- the ungrounded question dockets as an open matter.

It also re-judges the parts as they stand in the composition (table,
intake, CRM regeneration, transitions, refusal, commission) and
requires the whole segment to regenerate byte-identically.
Verdict line: COMBINED STAGE REPLAY: MATCH / NON_MATCH.
Standard library only."""
import hashlib, json, os, subprocess, sys, tempfile
from datetime import datetime, timedelta
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'vendor'))
import eos_join
from generate_crm import generate

def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
def entry_hash(seq, prev, payload): return hashlib.sha256(canon({'seq': seq, 'prev': prev, 'payload': payload})).hexdigest()
def branch_identity(genesis_digest, role):
    return hashlib.sha256((genesis_digest + '|' + role).encode('utf-8')).hexdigest()
def parse_ts(ts): return datetime.strptime(ts, '%Y-%m-%dT%H:%M:%SZ')
ok = True
def gate(name, good):
    global ok; ok &= bool(good); print(('PASS' if good else 'FAIL'), name)

def replay(entries, first_prev):
    prev = first_prev
    for i, e in enumerate(entries):
        if e['seq'] != i + 1 or e['prev'] != prev: return 'NON_MATCH'
        if entry_hash(e['seq'], e['prev'], e['payload']) != e['hash']: return 'NON_MATCH'
        prev = e['hash']
    return 'MATCH'

def load(rel):
    return [json.loads(l) for l in open(os.path.join(HERE, rel)) if l.strip()]

table = json.load(open(os.path.join(HERE, 'composition_table_gen01.json')))
intake = json.load(open(os.path.join(HERE, 'vendor', 'intake_gen01.json')))
seg = json.load(open(os.path.join(HERE, 'segment.json')))
kv = load('crossings/kv_chain.jsonl')
branch = load('crossings/assistant_chain.jsonl')
answers = load('segment/answers.jsonl')
crm = generate(intake)

# --- the table and the vendored parts ---
r = subprocess.run([sys.executable, os.path.join(HERE, 'check_table.py'),
                    os.path.join(HERE, 'composition_table_gen01.json')], capture_output=True, text=True)
gate('composition table conformant (coverage, row digests, table digest)',
     r.returncode == 0 and 'TABLE CONFORMANT' in r.stdout)
PINNED = {
    'intake_gen01.json': 'ccaf117cf6abaa0fa5c397f973c59398195fcaa714c47b83ca1dc9359a8220ae',
    'generate_crm.py': '270a09281944bb2d59a9d656d03c0567279c6cdaa9cf77d37f18d03042523afb',
    'crm_engine.py': '9a09dfb53f48beca7bd9c1773f5a2d1ed9b7d40b8318b3559706f228fc1b9735',
    'check_intake.py': 'dce0d192750e0f0f07787a171deab314c0e5f5faa1e0048910614b197e6c0237',
    'derive_rundown.py': 'd5e16bc18e94a1dcab626efdaafdaeb38e6447c82d6426ce24c2f6074f34363c',
    'assistant_table_gen01.json': 'f43d0c12583bdb757c8bcf1eada10da991c66ef47f6dd158464ab77619936611',
}
gate('vendored records byte-identical to their proven sources (intake, CRM generator + engine, W-3 deriver + table)',
     all(hashlib.sha256(open(os.path.join(HERE, 'vendor', n), 'rb').read()).hexdigest() == h
         for n, h in PINNED.items()))
r = subprocess.run([sys.executable, os.path.join(HERE, 'vendor', 'check_intake.py')],
                   capture_output=True, text=True)
gate('W-1 intake conformant under the vendored checker',
     r.returncode == 0 and 'INTAKE CONFORMANT' in r.stdout)
crm_filed = open(os.path.join(HERE, 'generated', 'crm.json')).read()
body = {k: v for k, v in crm.items() if k != 'crm_digest'}
gate('CRM regenerated from the intake is byte-identical; CRM digest recomputes',
     json.dumps(crm, indent=1, sort_keys=True) + '\n' == crm_filed
     and 'sha256:' + hashlib.sha256(canon(body)).hexdigest() == crm['crm_digest'] == seg['crm_digest'])

# --- the seed binding in situ ---
v = replay(kv, 'GENESIS')
gate('KV/CRM chain replay MATCH', v == 'MATCH' and kv[-1]['hash'] == seg['crossings']['kv_chain']['head'])
genesis_entry = kv[0]
genesis_digest = entry_hash(genesis_entry['seq'], genesis_entry['prev'], genesis_entry['payload'])
gate('genesis in situ: KV entry 1 is the genesis receipt and pins the genesis digest',
     genesis_entry['payload'].get('kind') == 'genesis' and genesis_digest == genesis_entry['hash']
     and genesis_digest == seg['crossings']['genesis_digest'])
vb = replay(branch, genesis_digest)
gate('Assistant branch replay MATCH from the genesis digest (first prev = genesis digest)',
     vb == 'MATCH' and branch[0]['prev'] == genesis_digest)
bif = next((e['payload'] for e in kv if e['payload'].get('kind') == 'bifurcation'), None)
gate('bifurcation receipt recomputes in situ (genesis, branch root, branch identity)',
     bif is not None and bif.get('branch') == 'ASSISTANT' and bif.get('genesis') == genesis_digest
     and bif.get('branch_root') == branch[0]['hash']
     and bif.get('branch_identity') == branch_identity(genesis_digest, 'ASSISTANT'))
def verify_binding(branch_entries, kv_entries):
    ge = kv_entries[0]
    gd = entry_hash(ge['seq'], ge['prev'], ge['payload'])
    if ge['payload'].get('kind') != 'genesis' or gd != ge['hash']: return False, 'GENESIS_MISMATCH'
    if not branch_entries or branch_entries[0]['prev'] != gd: return False, 'GENESIS_MISMATCH'
    rec = next((e['payload'] for e in kv_entries if e['payload'].get('kind') == 'bifurcation'
                and e['payload'].get('branch') == 'ASSISTANT'), None)
    if rec is None: return False, 'BIFURCATION_MISSING'
    if (rec.get('genesis') != gd or rec.get('branch_root') != branch_entries[0]['hash']
            or rec.get('branch_identity') != branch_identity(gd, 'ASSISTANT')):
        return False, 'BIFURCATION_RECOMPUTE'
    if replay(branch_entries, gd) != 'MATCH': return False, 'GENESIS_MISMATCH'
    return True, None
standing, predicate = verify_binding(branch, kv)
gate('binding check: standing holds for the Assistant branch (replay + recompute + genesis equality)',
     standing and predicate is None)

# --- the CRM operation, re-judged on the joined chain ---
pairs = {(p['from'], p['to']) for p in crm['transitions']}
def fold(entries):
    leads = {}
    for e in entries:
        p = e['payload']
        if p.get('kind') == 'lead_created':
            leads[p['lead']] = {'unit': p['unit'], 'agent': p['agent'], 'stage': 'new_lead',
                                'since': p['ts'], 'stage_entry': e['hash']}
        elif p.get('kind') == 'stage_transition':
            leads[p['lead']].update(stage=p['to'], since=p['ts'], stage_entry=e['hash'])
    return leads
state, trans_ok = {}, True
for e in kv:
    p = e['payload']
    if p.get('kind') == 'lead_created':
        state[p['lead']] = 'new_lead'
    elif p.get('kind') == 'stage_transition':
        if state.get(p['lead']) != p['from'] or (p['from'], p['to']) not in pairs:
            trans_ok = False
        state[p['lead']] = p['to']
ref = [e['payload'] for e in kv if e['payload'].get('kind') == 'transition_refused']
gate('every CRM stage transition admissible under the generated table; the refusal stands (TRANSITION_NOT_ADMISSIBLE, lead unmoved)',
     trans_ok and len(ref) == 1 and ref[0]['predicate'] == 'TRANSITION_NOT_ADMISSIBLE'
     and (ref[0]['from'], ref[0]['to']) not in pairs and state.get(ref[0]['lead']) == ref[0]['from'])
cross = [e for e in kv if e['payload'].get('kind') == 'commission_crossing']
cp = cross[0]['payload'] if len(cross) == 1 else {}
rule = next(u['commission'] for u in intake['business_units'] if u['id'] == cp.get('unit'))
total = cp.get('amount_cents', 0) * rule['rate_bps'] // 10000
agent_pay = total * rule['agent_bps'] // 10000
won = next((e for e in kv if e['payload'].get('kind') == 'stage_transition'
            and e['payload'].get('to') == 'won' and e['payload']['lead'] == cp.get('lead')), None)
gate('commission recomputed from the intake rule equals the receipted crossing; payout is the destination action',
     len(cross) == 1 and cp['rate_bps'] == rule['rate_bps'] and cp['agent_bps'] == rule['agent_bps']
     and cp['total_cents'] == total and cp['agent_payout_cents'] == agent_pay
     and cp['house_cents'] == total - agent_pay
     and cp['payout'] == {'to': cp['agent'], 'amount_cents': agent_pay, 'standing': 'PAID'}
     and won is not None and cp['refs']['won_entry'] == won['hash'])

# --- the mirrors between the two records ---
MIRROR_KINDS = {'crm_generated', 'lead_created', 'stage_transition', 'automation',
                'transition_refused', 'commission_crossing'}
kv_hashes = {e['hash'] for e in kv}
mirrors = {}
mirror_ok = True
for e in branch:
    p = e['payload']
    ref_entry = p.get('refs', {}).get('kv_entry')
    if ref_entry is not None:
        if ref_entry not in kv_hashes or ref_entry in mirrors: mirror_ok = False
        mirrors[ref_entry] = e
acts = [e for e in kv if e['payload'].get('kind') in MIRROR_KINDS]
fu = next((e['payload'] for e in branch if e['payload'].get('act_kind') == 'follow_up'
           and e['payload'].get('refs', {}).get('lead') == 'L-2'), None)
leads_now = fold(kv)
gate('mirrors complete: every CRM act on the KV chain has exactly one branch mirror naming it; every mirror names a standing entry',
     mirror_ok and len(mirrors) == len(acts) and all(e['hash'] in mirrors for e in acts)
     and fu is not None and fu['refs'].get('due_entry') == leads_now['L-2']['stage_entry']
     and len(branch) == len(acts) + 2)  # + BIRTH + the follow_up working act

# --- the rundown over the combined work ---
out = subprocess.run([sys.executable, os.path.join(HERE, 'vendor', 'derive_rundown.py'),
                      os.path.join(HERE, 'crossings', 'assistant_chain.jsonl'),
                      os.path.join(HERE, 'vendor', 'assistant_table_gen01.json'),
                      intake['kv_id'], '0'], capture_output=True, text=True)
rundown = json.loads(out.stdout) if out.returncode == 0 else {}
rec = seg['derivations_at_query']['rundown']
cats = {}
for i in rundown.get('items', []): cats[i['category']] = cats.get(i['category'], 0) + 1
gate('Assistant rundown re-derived from the bound branch equals the segment\'s (W-3 deriver, vendored)',
     hashlib.sha256(canon(rundown)).hexdigest() == rec['rundown_sha256']
     and rundown.get('head_seq') == rec['head_seq'] and len(rundown.get('items', [])) == rec['items']
     and cats == rec['categories'])

# --- EOS over the joined record ---
va = replay(answers, 'GENESIS')
gate('answers chain replay MATCH', va == 'MATCH' and answers[-1]['hash'] == seg['crossings']['answers_chain']['head'])
by_hash = {'KV': {e['hash']: e for e in kv}, 'ASSISTANT': {e['hash']: e for e in branch}}
def lookup(payload, dotted):
    cur = payload
    for part in dotted.split('.'):
        if not isinstance(cur, dict): return None
        cur = cur.get(part)
    return cur
def resolve_fragment(f, available):
    rec = f['record']
    if rec not in available: return False
    entries = kv if rec == 'KV' else branch
    entry = by_hash[rec].get(f['entry'])
    if entry is None: return False
    field = f['field']
    if field == 'derived.stage':
        return (leads_now.get(f.get('subject'), {}).get('stage_entry') == f['entry']
                and leads_now[f['subject']]['stage'] == f['value'])
    if field == 'derived.due_at':
        l = leads_now.get(f.get('subject'), {})
        if l.get('stage_entry') != f['entry']: return False
        days = crm['follow_up_cadence_days'].get(l['stage'])
        if days is None: return False
        return (parse_ts(l['since']) + timedelta(days=days)).strftime('%Y-%m-%dT%H:%M:%SZ') == f['value']
    if field == 'derived.follow_up_count':
        if f['entry'] != branch[-1]['hash']: return False
        n = sum(1 for e in branch if e['payload'].get('act_kind') == 'follow_up'
                and e['payload'].get('refs', {}).get('lead') == f.get('subject'))
        return n == f['value']
    return lookup(entry['payload'], field) == f['value']
def ground(fragments, available):
    return all(resolve_fragment(f, available) for f in fragments)
def citations_of(p):
    out = []
    for f in p['fragments']:
        if f['entry'] not in out: out.append(f['entry'])
    return out
ans = {e['payload']['qid']: e['payload'] for e in answers if 'qid' in e['payload']}
qa = ans.get('Q-A', {})
gate('answer Q-A grounds in RECORD_KV alone: every fragment recomputes and the text re-renders',
     qa.get('kind') == 'ANSWER' and all(f['record'] == 'KV' for f in qa.get('fragments', []))
     and ground(qa['fragments'], {'KV', 'ASSISTANT'})
     and eos_join.render(qa['template'], qa['fragments']) == qa['text']
     and qa['citations'] == citations_of(qa))
qb = ans.get('Q-B', {})
gate('answer Q-B spans both records: every fragment recomputes against the record it names and the text re-renders',
     qb.get('kind') == 'ANSWER' and {f['record'] for f in qb.get('fragments', [])} == {'KV', 'ASSISTANT'}
     and ground(qb['fragments'], {'KV', 'ASSISTANT'})
     and eos_join.render(qb['template'], qb['fragments']) == qb['text']
     and qb['citations'] == citations_of(qb))
gate('control: Q-B cannot be grounded with RECORD_ASSISTANT withheld, nor with RECORD_KV withheld',
     not ground(qb.get('fragments', []), {'KV'}) and not ground(qb.get('fragments', []), {'ASSISTANT'}))
qc = ans.get('Q-C', {})
docket = json.load(open(os.path.join(HERE, 'segment', 'docket.json')))
derived_docket = {'matters': [{'matter': e['payload']['matter_id'], 'state': 'OPEN',
                                'question': e['payload']['question']}
                               for e in answers if e['payload'].get('kind') == 'OPEN_MATTER'],
                  'open': sum(1 for e in answers if e['payload'].get('kind') == 'OPEN_MATTER'),
                  'determined': 0}
gate('question Q-C docketed as an open matter, not answered; the derived docket agrees',
     qc.get('kind') == 'OPEN_MATTER'
     and not any(p.get('kind') == 'ANSWER' and p.get('qid') == 'Q-C' for p in ans.values())
     and docket == derived_docket)

# --- regeneration byte-identity ---
import run_segment
tmp = tempfile.mkdtemp(prefix='combined-regen-')
run_segment.run(tmp)
same = True
for rel in ('crossings/kv_chain.jsonl', 'crossings/assistant_chain.jsonl', 'generated/crm.json',
            'segment/answers.jsonl', 'segment/docket.json', 'segment.json'):
    same &= open(os.path.join(HERE, rel), 'rb').read() == open(os.path.join(tmp, rel), 'rb').read()
gate('regeneration byte-identical (chains, CRM, answers, docket, segment)', same)

verdict = 'MATCH' if ok else 'NON_MATCH'
print(f'COMBINED STAGE REPLAY: {verdict}')
sys.exit(0 if ok else 1)
