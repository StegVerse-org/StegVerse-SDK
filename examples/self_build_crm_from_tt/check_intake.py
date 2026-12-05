#!/usr/bin/env python3
"""Check the CRM intake GEN 01: the pinned digest must recompute from
the intake body, and the owner's answers must be complete as data —
units each carrying a commission rule, a pipeline whose terminal set
closes the stage list, a cadence covering every open stage, a roster
whose assignments name real units, and automation rules that fire on
real stages. Standard library only."""
import json, hashlib, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
ok = True
def gate(name, good):
    global ok; ok &= bool(good); print(('PASS' if good else 'FAIL'), name)
t = json.load(open(os.path.join(HERE, 'intake_gen01.json')))
pin = t.get('intake_digest', '')
body = {k: v for k, v in t.items() if k != 'intake_digest'}
recomputed = 'sha256:' + hashlib.sha256(canon(body)).hexdigest()
gate(f'intake digest recomputes ({recomputed})', recomputed == pin)
units = t.get('business_units', [])
gate('at least one business unit', len(units) >= 1)
unit_ids = [u['id'] for u in units]
gate('unit ids unique', len(unit_ids) == len(set(unit_ids)))
gate('every unit carries a commission rule (rate_bps, agent_bps)',
     all(0 < u['commission']['rate_bps'] <= 10000 and 0 <= u['commission']['agent_bps'] <= 10000 for u in units))
pipe = t.get('pipeline', {})
stages = pipe.get('stages', [])
terminal = set(pipe.get('terminal', []))
gate('pipeline has at least two stages', len(stages) >= 2)
gate('final stage is terminal', stages and stages[-1] in terminal)
gate('exit stages are terminal', all(s in terminal for s in pipe.get('exit_stages', [])))
gate('terminal set is closed over stages + exit stages', terminal <= set(stages) | set(pipe.get('exit_stages', [])))
open_stages = [s for s in stages if s not in terminal]
cad = t.get('follow_up_cadence_days', {})
gate('cadence covers every open stage', all(s in cad and cad[s] > 0 for s in open_stages))
agents = t.get('agents', [])
gate('roster is non-empty', len(agents) >= 1)
gate('every agent assignment names a real unit', all(set(a['units']) <= set(unit_ids) and a['units'] for a in agents))
gate('every unit has at least one assigned agent', all(any(u in a['units'] for a in agents) for u in unit_ids))
gate('automation rules fire on real stages', all(r['on_stage'] in stages for r in t.get('automation_rules', [])))
gate('payout terms name the on_won trigger', t.get('payout_terms', {}).get('trigger') == 'on_won')
print('INTAKE CONFORMANT' if ok else 'INTAKE NON_CONFORMANT')
sys.exit(0 if ok else 1)
