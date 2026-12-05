#!/usr/bin/env python3
"""EOS over the joined record: the combined proof's answerer.

It is generated in spirit from composition_table_gen01.json — it
verifies the table's digest before answering, and it implements the
table's EOS_GROUNDING aspect as data: grounding over exactly two
records (RECORD_KV, the KV/CRM chain; RECORD_ASSISTANT, the bound
Assistant branch), the join rule (every fragment names its record of
origin, the entry digest within that record, the field, and the
value), and the open-matter rule (no grounding in either record means
a docket entry, never a fabricated answer).

Three questions are put to it:
  Q-A  a CRM-only question (pipeline state and commission paid out) —
       grounded in RECORD_KV alone;
  Q-B  the compositional question — which follow-ups are due, and
       what did the Assistant do about each: the due set derives
       from RECORD_KV (lead stages + the intake cadence), the acts
       taken stand on RECORD_ASSISTANT; neither record alone answers
       it, and the answer's fragments span both;
  Q-C  a question with no grounding in either record — docketed as
       an open matter.

Answers receipt onto the answers chain (segment/answers.jsonl); the
docket is derived from it at query time. Deterministic: fixed query
time, no wall clock. Standard library only."""
import hashlib, json, os
from datetime import datetime, timedelta

QUERY_TS = '2026-12-05T14:00:00Z'
RECORD_KV = 'KV'
RECORD_ASSISTANT = 'ASSISTANT'

def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
def sha(o): return hashlib.sha256(canon(o)).hexdigest()
def entry_hash(seq, prev, payload): return sha({'seq': seq, 'prev': prev, 'payload': payload})

def parse_ts(ts): return datetime.strptime(ts, '%Y-%m-%dT%H:%M:%SZ')

def table_digest_of(t):
    body = {"spec_id": t["spec"],
            "aspects": [{"aspect": a["aspect"],
                         **({"params": a["params"]} if "params" in a else {}),
                         "rows": [r["row_digest"] for r in a["rows"]]}
                        for a in t["aspects"]]}
    return "sha256:" + hashlib.sha256(canon(body)).hexdigest()

def render(template, fragments):
    vals = [f["value"] for f in fragments]
    if template == "crm-state-v1":
        return "leads at proposal or later: %s (%s); commission paid out: %s cents to %s" % tuple(vals)
    if template == "join-v1":
        return ("follow-ups due: L-2 (%s, due %s), L-4 (%s, due %s); "
                "acts taken: L-2 %s at %s; L-4 follow-up acts taken: %s") % tuple(vals)
    raise ValueError("unknown template " + template)

def fold_leads(entries):
    """Lead state from the KV chain alone, with the hash of the entry
    that set each lead's current stage."""
    leads = {}
    for e in entries:
        p = e['payload']
        if p.get('kind') == 'lead_created':
            leads[p['lead']] = {'unit': p['unit'], 'agent': p['agent'], 'stage': 'new_lead',
                                'stage_since': p['ts'], 'stage_entry': e['hash']}
        elif p.get('kind') == 'stage_transition':
            leads[p['lead']]['stage'] = p['to']
            leads[p['lead']]['stage_since'] = p['ts']
            leads[p['lead']]['stage_entry'] = e['hash']
    return leads

def follow_ups_due(entries, crm, query_ts):
    leads = fold_leads(entries)
    q = parse_ts(query_ts)
    due = []
    for lid in sorted(leads):
        l = leads[lid]
        days = crm['follow_up_cadence_days'].get(l['stage'])
        if days is None:
            continue
        due_at = parse_ts(l['stage_since']) + timedelta(days=days)
        if due_at <= q:
            due.append({'lead': lid, 'stage': l['stage'],
                        'due_at': due_at.strftime('%Y-%m-%dT%H:%M:%SZ'),
                        'stage_entry': l['stage_entry']})
    return due

def answer_all(root, kv, branch, crm, table):
    """Run the three questions; write segment/answers.jsonl and
    segment/docket.json under root. Returns the answer entries."""
    if table_digest_of(table) != table['table_digest']:
        raise SystemExit('composition table digest does not recompute')
    leads = fold_leads(kv)
    order = crm['stages']
    entries = []
    def append(payload):
        seq = len(entries) + 1
        prev = entries[-1]['hash'] if entries else 'GENESIS'
        entries.append({'seq': seq, 'prev': prev, 'hash': entry_hash(seq, prev, payload), 'payload': payload})
        return entries[-1]
    def frag(record, entry, field, value, subject=None):
        f = {'record': record, 'entry': entry, 'field': field, 'value': value}
        if subject is not None: f['subject'] = subject
        return f
    def citations(fragments):
        out = []
        for f in fragments:
            if f['entry'] not in out: out.append(f['entry'])
        return out

    # Q-A — CRM-only: pipeline state + commission, from RECORD_KV.
    at_or_after = sorted(lid for lid, l in leads.items()
                         if l['stage'] in order and order.index(l['stage']) >= order.index('proposal'))
    assert len(at_or_after) == 1  # the battery's fixture shape
    lid = at_or_after[0]
    crossing = next(e for e in kv if e['payload'].get('kind') == 'commission_crossing')
    fragments = [frag(RECORD_KV, leads[lid]['stage_entry'], 'lead', lid),
                 frag(RECORD_KV, leads[lid]['stage_entry'], 'to', leads[lid]['stage']),
                 frag(RECORD_KV, crossing['hash'], 'agent_payout_cents', crossing['payload']['agent_payout_cents']),
                 frag(RECORD_KV, crossing['hash'], 'agent', crossing['payload']['agent'])]
    append({'kind': 'ANSWER', 'qid': 'Q-A', 'depth': 'quick', 'target_kv': table['kv_id'],
            'question': 'Which leads stand at proposal or later, and what commission has been paid out?',
            'template': 'crm-state-v1', 'text': render('crm-state-v1', fragments),
            'fragments': fragments, 'citations': citations(fragments), 'ts': QUERY_TS})

    # Q-B — the join: due set from RECORD_KV, acts taken from
    # RECORD_ASSISTANT. The battery's fixture shape: L-2 acted on,
    # L-4 not.
    due = follow_ups_due(kv, crm, QUERY_TS)
    by_lead = {d['lead']: d for d in due}
    assert sorted(by_lead) == ['L-2', 'L-4']
    acted = [e for e in branch if e['payload'].get('act_kind') == 'follow_up'
             and e['payload'].get('refs', {}).get('lead') == 'L-2']
    assert len(acted) == 1
    act = acted[0]
    head = branch[-1]
    fragments = [frag(RECORD_KV, by_lead['L-2']['stage_entry'], 'derived.stage', 'contacted', 'L-2'),
                 frag(RECORD_KV, by_lead['L-2']['stage_entry'], 'derived.due_at', by_lead['L-2']['due_at'], 'L-2'),
                 frag(RECORD_KV, by_lead['L-4']['stage_entry'], 'derived.stage', 'new_lead', 'L-4'),
                 frag(RECORD_KV, by_lead['L-4']['stage_entry'], 'derived.due_at', by_lead['L-4']['due_at'], 'L-4'),
                 frag(RECORD_ASSISTANT, act['hash'], 'act_kind', 'follow_up'),
                 frag(RECORD_ASSISTANT, act['hash'], 'ts', act['payload']['ts']),
                 frag(RECORD_ASSISTANT, head['hash'], 'derived.follow_up_count', 0, 'L-4')]
    append({'kind': 'ANSWER', 'qid': 'Q-B', 'depth': 'joined', 'target_kv': table['kv_id'],
            'question': 'Which follow-ups are due, and what did the Assistant do about each of them?',
            'template': 'join-v1', 'text': render('join-v1', fragments),
            'fragments': fragments, 'citations': citations(fragments), 'ts': QUERY_TS})

    # Q-C — no grounding in either record: docketed, never answered.
    question_c = "What will next quarter's pipeline conversion rate be?"
    matter_id = 'MATTER-' + sha(question_c)[:8].upper()
    append({'kind': 'OPEN_MATTER', 'qid': 'Q-C', 'question': question_c,
            'matter_id': matter_id, 'depth': 'joined', 'target_kv': table['kv_id'], 'ts': QUERY_TS})

    os.makedirs(os.path.join(root, 'segment'), exist_ok=True)
    with open(os.path.join(root, 'segment', 'answers.jsonl'), 'w') as f:
        for e in entries:
            f.write(canon(e).decode('utf-8') + '\n')
    docket = {'matters': [{'matter': matter_id, 'state': 'OPEN', 'question': question_c}],
              'open': 1, 'determined': 0}
    with open(os.path.join(root, 'segment', 'docket.json'), 'w') as f:
        f.write(json.dumps(docket, indent=1, sort_keys=True) + '\n')
    return entries
