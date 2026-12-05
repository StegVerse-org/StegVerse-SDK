#!/usr/bin/env python3
"""GEN 02 - the replay, extended with the byte-identity gates the GEN 01
replay could not see: a rebuilt chain must equal the filed crossings chain
BYTE FOR BYTE. GEN 01 verified replay agreement and row conformance, which a
random genesis identity passes; reproducibility is a byte property.

SDK Demo Library verification for SELF_BUILD_FROM_TT_GEN02: the replay.
Rebuilds the segment from this package alone, in a temp directory:
 1. Generate a node from the GEN 03 table; run the cycle. The trajectory
    must end CROSSING=HELD - GEN 03 has no exit from HELD (gap G-3).
 2. Generate a node from the GEN 04 table; run the same cycle. The held
    crossing must complete (HELD->OUTSIDE) and the node reach STANDING.
 3. Verify the two filed run chains in crossings/ replay MATCH and every
    entry is a row of its table.
Prints SEGMENT REPLAY: MATCH and exits 0 only if every check passes.
Standard library only; no network."""
import json, hashlib, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':')).encode()
def run(node, *args):
    return json.loads(subprocess.run([sys.executable, node, *args], capture_output=True, text=True).stdout)
def replay_file(path):
    es = [json.loads(l) for l in open(path) if l.strip()]; prev, v = 'GENESIS', 'MATCH'
    for e in es:
        if e['prev'] != prev or e['hash'] != hashlib.sha256(e['prev'].encode() + canon(e['content'])).hexdigest(): v = 'NON_MATCH'
        prev = e['hash']
    return v, es
def check_chain_against_table(es, table):
    rows = {(a['aspect'], r['from'], r['to']) for a in table['aspects'] for r in a['rows']}
    st = {a['aspect']: a['initial'] for a in table['aspects']}
    for e in es:
        c = e['content']
        if (c['aspect'], c['from'], c['to']) not in rows: return False
        if c.get('index_in_pair') == 1: continue
        if c['from'] != st[c['aspect']]: return False
        st[c['aspect']] = c['to']
    return st
ok = True
def gate(name, good):
    global ok; ok &= bool(good); print(('PASS' if good else 'FAIL'), name)
t3 = json.load(open(os.path.join(HERE, 'transition_table_gen03.json')))
t4 = json.load(open(os.path.join(HERE, 'transition_table_gen04.json')))
with tempfile.TemporaryDirectory() as td:
    for table, name, expect_held in [(t3, 'gen03', True), (t4, 'gen04', False)]:
        inst = os.path.join(td, name)
        subprocess.run([sys.executable, os.path.join(HERE, 'generate_from_tt.py'), os.path.join(HERE, f'transition_table_{name}.json'), inst], capture_output=True, text=True, check=True)
        node = os.path.join(inst, 'node.py')
        gate(f'{name}: pre-birth crossing refused by guard', 'refused' in run(node, 'cross', 'admit', 'SV-011'))
        run(node, 'genesis', 'library replay'); run(node, 'ingress', '{"probe":"replay"}')
        run(node, 'cross', 'deny', 'SV-011')
        r = run(node, 'cross', 'admit', 'SV-011')
        if expect_held:
            gate('gen03: re-presentation refused - no row out of HELD (gap G-3)', 'refused' in r)
        else:
            gate('gen04: held crossing completes (HELD->OUTSIDE)', r.get('fired') == 'CROSSING HELD->OUTSIDE')
        run(node, 'claim', 'library replay'); s = run(node, 'standing')
        gate(f'{name}: standing reached by replay MATCH', s.get('replay') == 'MATCH')
        run(node, 'release')
        v, es = replay_file(os.path.join(inst, 'chain.jsonl'))
        st = check_chain_against_table(es, table)
        gate(f'{name}: rebuilt chain replays MATCH, every entry a table row', v == 'MATCH' and st is not False)
        if expect_held: gate('gen03: trajectory ends CROSSING=HELD', st['CROSSING'] == 'HELD')
        else: gate('gen04: trajectory ends CROSSING=OUTSIDE, STANDING=STANDING', st['CROSSING'] == 'OUTSIDE' and st['STANDING'] == 'STANDING')
for fn, table in [('run02_gen03_chain.jsonl', t3), ('run03_gen04_chain.jsonl', t4)]:
    v, es = replay_file(os.path.join(HERE, 'crossings', fn))
    gate(f'filed crossings {fn}: replay {v}, rows conform', v == 'MATCH' and check_chain_against_table(es, table) is not False)
with tempfile.TemporaryDirectory() as td2:
    for table, name, fn in [(t3, 'gen03', 'run02_gen03_chain.jsonl'), (t4, 'gen04', 'run03_gen04_chain.jsonl')]:
        inst = os.path.join(td2, name)
        subprocess.run([sys.executable, os.path.join(HERE, 'generate_from_tt.py'), os.path.join(HERE, f'transition_table_{name}.json'), inst], capture_output=True, text=True, check=True)
        node = os.path.join(inst, 'node.py')
        run(node, 'genesis', 'library replay'); run(node, 'ingress', '{"probe":"replay"}')
        if name == 'gen03':
            run(node, 'read')
            run(node, 'cross', 'deny', 'SV-011'); run(node, 'cross', 'admit', 'SV-011')
        else:
            run(node, 'cross', 'deny', 'SV-011'); run(node, 'cross', 'admit', 'SV-011')
            run(node, 'read')
        run(node, 'claim', 'library replay'); run(node, 'standing'); run(node, 'release')
        rebuilt = open(os.path.join(inst, 'chain.jsonl'), 'rb').read()
        filed = open(os.path.join(HERE, 'crossings', fn), 'rb').read()
        gate(f'{name}: regenerated chain byte-identical to filed crossings chain', rebuilt == filed)
print('SEGMENT REPLAY:', 'MATCH' if ok else 'NON_MATCH')
sys.exit(0 if ok else 1)
