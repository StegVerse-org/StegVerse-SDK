#!/usr/bin/env python3
"""The blind deriver for the W-3 stage proof. It reads ONLY a chain file
(or a prefix of one) and the governing table, and emits the Assistant
rundown as canonical JSON bytes on stdout. It holds no state, imports no
surface code, and evaluates the derivation rules from the table as data:
the select, the ordered category rules, the headline fold, the ordering,
and standing (head_seq, new_count) as folds.

Usage: derive_rundown.py CHAIN TABLE KV_ID SINCE_SEQ [UPTO]
UPTO, when given, restricts the derivation to the first UPTO entries —
the chain prefix at that point in its growth. Standard library only."""
import json, sys
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')

def lookup(payload, dotted):
    cur = payload
    for part in dotted.split('.'):
        if not isinstance(cur, dict): return None
        cur = cur.get(part)
    return cur

def matches(payload, when):
    for key, want in when.items():
        if key.endswith('_endswith'):
            val = payload.get(key[:-len('_endswith')])
            if not (isinstance(val, str) and val.endswith(want)): return False
        elif lookup(payload, key) != want:
            return False
    return True

def derive(entries, table, kv_id, since_seq):
    rules = table['derivation_rules']
    sel = rules['entry_select']
    items = []
    for e in entries:
        p = e['payload']
        if any(p.get(k) != v for k, v in sel.items()): continue
        category = None
        for r in rules['category_rules']:
            if matches(p, r['when']): category = r['category']; break
        headline = None
        for f in rules['headline_rule']['first_present']:
            if p.get(f): headline = p[f]; break
        item = {"act_id": p.get('act_id'), "seq": e['seq'], "ts": p.get('ts'),
                "act_kind": p.get('act_kind'), "category": category, "headline": headline}
        items.append({k: item[k] for k in rules['item_fields']})
    items.sort(key=lambda i: i['seq'] or 0, reverse=True)
    head_seq = items[0]['seq'] if items else 0
    new_count = sum(1 for i in items if (i['seq'] or 0) > since_seq)
    return {"kv_id": kv_id, "items": items, "head_seq": head_seq, "new_count": new_count}

def main():
    chain_path, table_path, kv_id = sys.argv[1], sys.argv[2], sys.argv[3]
    since_seq = int(sys.argv[4]); upto = int(sys.argv[5]) if len(sys.argv) > 5 else None
    entries = [json.loads(l) for l in open(chain_path) if l.strip()]
    if upto is not None: entries = entries[:upto]
    table = json.load(open(table_path))
    sys.stdout.write(canon(derive(entries, table, kv_id, since_seq)).decode('utf-8') + "\n")

if __name__ == '__main__':
    main()
