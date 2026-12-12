#!/usr/bin/env python3
"""GEN 02 - cured generator. The GEN 01 generator minted the genesis identity
from os.urandom, so a regenerated node chain could never be byte-identical to
a filed one (found by the 2026-12-05 byte-regeneration test across the eight
stage packages: 15 of 16 chains byte-identical, the node genesis the one
difference). GEN 02 derives the identity from the table digest and the birth
act - the production StegNode derivation - so the same act under the same
table re-materializes the same node on any surface.

Generate a StegNode from a transition table alone.
Usage: python3 generate_from_tt.py <table.json> <instance_dir>
The emitted node carries the table as data and executes every act by row
lookup: an act with no row in the table cannot happen, so the node's
trajectory is determined by the table, not by generator code.
Standard library only."""
import json, hashlib, os, sys
ENGINE = r'''#!/usr/bin/env python3
import json, hashlib, os, sys
TABLE = __TABLE__
HERE = os.path.dirname(os.path.abspath(__file__))
CHAIN = os.path.join(HERE, 'chain.jsonl')
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':')).encode()
def entries():
    if not os.path.exists(CHAIN): return []
    return [json.loads(l) for l in open(CHAIN) if l.strip()]
def append(content):
    es = entries(); prev = es[-1]['hash'] if es else 'GENESIS'
    e = {'i': len(es) + 1, 'prev': prev, 'content': content}
    e['hash'] = hashlib.sha256(prev.encode() + canon(content)).hexdigest()
    with open(CHAIN, 'a') as f: f.write(json.dumps(e, sort_keys=True) + '\n')
    return e
def replay(es=None):
    es = entries() if es is None else es; prev = 'GENESIS'
    for e in es:
        if e['prev'] != prev or e['hash'] != hashlib.sha256(e['prev'].encode() + canon(e['content'])).hexdigest(): return 'NON_MATCH'
        prev = e['hash']
    return 'MATCH'
def aspect_states(es=None):
    es = entries() if es is None else es
    st = {a['aspect']: a['initial'] for a in TABLE['aspects']}
    for e in es:
        if 'aspect' in e['content']: st[e['content']['aspect']] = e['content']['to']
    return st
def find_row(aspect, frm, act_hint):
    for a in TABLE['aspects']:
        if a['aspect'] != aspect: continue
        for r in a['rows']:
            if r['from'] == frm and act_hint in (r['guard'] + ' ' + r['block']): return r
    return None
def fire(aspect, act_hint, payload=None, pair=None):
    st = aspect_states(); frm = st[aspect]
    row = find_row(aspect, frm, act_hint)
    if row is None: return {'refused': f'no TT row: {aspect} from {frm} via {act_hint}'}
    if 'EXISTENCE=BORN' in row['guard'] and st['EXISTENCE'] != 'BORN':
        return {'refused': f"guard unmet: {row['guard']}"}
    base = {'aspect': aspect, 'from': row['from'], 'to': row['to'], 'guard': row['guard'], 'block': row['block'], 'payload': payload}
    if pair is not None:
        pid = hashlib.sha256(canon([aspect, row['to'], pair])).hexdigest()[:16]
        ea = append({**base, 'pair_id': pid, 'index_in_pair': 0, 'member': pair[0]})
        append({**base, 'pair_id': pid, 'index_in_pair': 1, 'member': pair[1], 'pair_anchor': ea['hash']})
    else:
        append(base)
    if aspect != 'READABILITY':
        if aspect_states()['READABILITY'] == 'CURRENT':
            fire('READABILITY', 'a transition lands after the last read')
    return {'fired': f"{aspect} {row['from']}->{row['to']}"}
if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'genesis':
        print(json.dumps(fire('EXISTENCE', 'an act needs the node', pair=[{'form': 'birth_receipt', 'act': sys.argv[2]}, {'form': 'identity_binding', 'identity': hashlib.sha256((TABLE['table_digest'] + '|' + sys.argv[2]).encode()).hexdigest(), 'derived_from': 'table digest + birth act'}])))
    elif cmd == 'ingress': print(json.dumps(fire('INPUT', 'ingress is unconditional', payload=json.loads(sys.argv[2]))))
    elif cmd == 'read':
        st = aspect_states(); hint = 'query' if st['READABILITY'] == 'UNREAD' else 're-query'
        r = fire('READABILITY', hint); es = entries()
        print(json.dumps({**r, 'entries': len(es), 'states': aspect_states(), 'standing_by_replay': replay()}))
    elif cmd == 'cross':
        door = sys.argv[2]
        hint = 'governed door (InTr) admits' if door == 'admit' else 'governed door denies'
        pair = [{'receipt_out': {'destination': sys.argv[3]}}, {'receipt_in': {'destination': sys.argv[3]}}] if door == 'admit' else None
        print(json.dumps(fire('CROSSING', hint, payload={'destination': sys.argv[3]}, pair=pair)))
    elif cmd == 'claim': print(json.dumps(fire('STANDING', 'a claim is asserted', payload=sys.argv[2])))
    elif cmd == 'standing':
        v = replay(); hint = 'replay(chain) = MATCH' if v == 'MATCH' else 'replay(chain) != MATCH'
        print(json.dumps({**fire('STANDING', hint), 'replay': v}))
    elif cmd == 'release': print(json.dumps(fire('EXISTENCE', 'the act completes')))
'''
def main():
    table = json.load(open(sys.argv[1])); out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, 'node.py'), 'w').write(ENGINE.replace('__TABLE__', json.dumps(table)))
    json.dump(table, open(os.path.join(out, 'table_used.json'), 'w'), indent=1)
    man = {fn: hashlib.sha256(open(os.path.join(out, fn), 'rb').read()).hexdigest() for fn in ['node.py', 'table_used.json']}
    json.dump({'instance': 'StegNode generated from the transition table alone', 'table_digest': table['table_digest'], 'members': man},
              open(os.path.join(out, 'manifest.json'), 'w'), indent=1)
    print('generated from', table['table_digest'])
if __name__ == '__main__': main()
