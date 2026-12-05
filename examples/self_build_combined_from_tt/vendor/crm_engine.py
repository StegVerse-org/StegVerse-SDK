#!/usr/bin/env python3
"""The CRM engine: the folds the segment driver performs against the
generated CRM. Every function is a derivation — admissibility from the
generated transition table, commission from the unit's rule as data,
lead state / performance / follow-ups as folds of the CompanyKV chain
at query time. The replay (run_proof.py) re-implements these folds
independently and compares; nothing here is trusted by the replay.
Standard library only."""
from datetime import datetime, timedelta

def parse_ts(ts): return datetime.strptime(ts, '%Y-%m-%dT%H:%M:%SZ')

def admissible(crm, frm, to):
    return any(p['from'] == frm and p['to'] == to for p in crm['transitions'])

def commission(crm, unit_id, amount_cents):
    rule = crm['units'][unit_id]['commission']
    total = amount_cents * rule['rate_bps'] // 10000
    agent = total * rule['agent_bps'] // 10000
    return {'unit': unit_id, 'amount_cents': amount_cents,
            'rate_bps': rule['rate_bps'], 'agent_bps': rule['agent_bps'],
            'house_bps': rule['house_bps'], 'total_cents': total,
            'agent_payout_cents': agent, 'house_cents': total - agent}

def fold_leads(entries):
    """Lead state from the chain alone: creation fixes unit + agent;
    only successful stage_transition entries move a lead."""
    leads = {}
    for e in entries:
        p = e['payload']
        if p.get('kind') == 'lead_created':
            leads[p['lead']] = {'unit': p['unit'], 'agent': p['agent'],
                                'stage': 'new_lead', 'stage_since': p['ts'],
                                'amount_cents': None}
        elif p.get('kind') == 'stage_transition':
            leads[p['lead']]['stage'] = p['to']
            leads[p['lead']]['stage_since'] = p['ts']
            if p.get('amount_cents') is not None:
                leads[p['lead']]['amount_cents'] = p['amount_cents']
    return leads

def performance(entries, crm):
    """One row per agent on the roster: leads held, current-stage
    counts, wins, and commission earned — folded at query time."""
    leads = fold_leads(entries)
    earned = {a: 0 for a in crm['agents']}
    for e in entries:
        p = e['payload']
        if p.get('kind') == 'commission_crossing':
            earned[p['agent']] += p['agent_payout_cents']
    rows = []
    for aid in sorted(crm['agents']):
        mine = {lid: l for lid, l in leads.items() if l['agent'] == aid}
        stages = {}
        for l in mine.values():
            stages[l['stage']] = stages.get(l['stage'], 0) + 1
        rows.append({'agent': aid, 'leads': len(mine),
                     'won': sum(1 for l in mine.values() if l['stage'] == 'won'),
                     'commission_earned_cents': earned[aid], 'stages': stages})
    return rows

def follow_ups_due(entries, crm, query_ts):
    """Due = the lead stands in an open stage and the cadence for that
    stage, counted from the moment the lead entered it, has elapsed by
    the query time. Terminal stages owe no follow-up."""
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
                        'due_at': due_at.strftime('%Y-%m-%dT%H:%M:%SZ')})
    return due
