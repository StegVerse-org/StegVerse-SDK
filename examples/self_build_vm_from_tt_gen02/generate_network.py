#!/usr/bin/env python3
"""Generate a StegNetwork from the NETWORK transition table alone.
Usage: python3 generate_network.py <network_table.json> <network_dir>
The emitted app carries its table as data and executes acts by row lookup.
Its one app-specific power is DERIVE: read the record it faces, replay it,
and present the derived face - the app holds no state of its own.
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
    if 'requires EXISTENCE=' in row['guard']:
        need = row['guard'].split('requires EXISTENCE=')[1].split(';')[0].strip()
        if st['EXISTENCE'] != need: return {'refused': f"guard unmet: {row['guard']}"}
    base = {'aspect': aspect, 'from': row['from'], 'to': row['to'], 'guard': row['guard'], 'block': row['block'], 'payload': payload}
    if pair is not None:
        pid = hashlib.sha256(canon([aspect, row['to'], pair])).hexdigest()[:16]
        ea = append({**base, 'pair_id': pid, 'index_in_pair': 0, 'member': pair[0]})
        append({**base, 'pair_id': pid, 'index_in_pair': 1, 'member': pair[1], 'pair_anchor': ea['hash']})
    else:
        append(base)
    return {'fired': f"{aspect} {row['from']}->{row['to']}"}
def replay_foreign(path):
    es = [json.loads(l) for l in open(path) if l.strip()]; prev, v = 'GENESIS', 'MATCH'
    for e in es:
        if e['prev'] != prev or e['hash'] != hashlib.sha256(e['prev'].encode() + canon(e['content'])).hexdigest(): v = 'NON_MATCH'
        prev = e['hash']
    return v, es, prev
if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'link':
        faced = sys.argv[2]
        v, fes, fhead = replay_foreign(faced)
        print(json.dumps(fire('EXISTENCE', 'an act needs a path', pair=[{'form': 'link_receipt', 'act': sys.argv[3]}, {'form': 'record_binding', 'faced_chain': os.path.basename(faced), 'faced_head_at_link': fhead, 'faced_replay': v}])))
    elif cmd == 'submit': print(json.dumps(fire('INPUT', 'a transmission request is unconditional', payload=json.loads(sys.argv[2]))))
    elif cmd == 'sense':
        st = aspect_states()
        hint = 'query' if st['READABILITY'] == 'UNREAD' else ('re-query after the degraded segment replays MATCH' if st['READABILITY'] == 'DEGRADED' else 'query')
        r = fire('READABILITY', hint)
        print(json.dumps({**r, 'path_state': aspect_states()['READABILITY']}))
    elif cmd == 'degrade': print(json.dumps(fire('READABILITY', 'a loss is localized', payload={'segment': sys.argv[2], 'downstream': 'SHADOWED'})))
    elif cmd == 'transit':
        door = sys.argv[2]
        hint = 'governed door (InTr) admits the transit' if door == 'admit' else 'governed door denies the transit'
        pair = [{'receipt_out': {'destination': sys.argv[3]}}, {'receipt_in': {'destination': sys.argv[3]}}] if door == 'admit' else None
        print(json.dumps(fire('CROSSING', hint, payload=json.loads(sys.argv[4]) if len(sys.argv) > 4 else {'destination': sys.argv[3]}, pair=pair)))
    elif cmd == 'claim': print(json.dumps(fire('STANDING', 'a claim is asserted', payload=sys.argv[2])))
    elif cmd == 'standing':
        faced = sys.argv[2]; v, fes, fhead = replay_foreign(faced)
        hint = 'replay(carried_records) = MATCH' if v == 'MATCH' else 'replay(carried_records) != MATCH'
        print(json.dumps({**fire('STANDING', hint), 'carried_replay': v}))
    elif cmd == 'unlink': print(json.dumps(fire('EXISTENCE', 'the act completes')))
'''

def main():
    table = json.load(open(sys.argv[1])); out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, 'network.py'), 'w').write(ENGINE.replace('__TABLE__', json.dumps(table)))
    json.dump(table, open(os.path.join(out, 'table_used.json'), 'w'), indent=1)
    man = {fn: hashlib.sha256(open(os.path.join(out, fn), 'rb').read()).hexdigest() for fn in ['network.py', 'table_used.json']}
    json.dump({'instance': 'StegNetwork generated from the NETWORK transition table alone', 'table_digest': table['table_digest'], 'members': man},
              open(os.path.join(out, 'manifest.json'), 'w'), indent=1)
    print('network generated from', table['table_digest'])
if __name__ == '__main__': main()
