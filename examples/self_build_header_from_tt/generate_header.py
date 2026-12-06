#!/usr/bin/env python3
"""Header instance generator: emits a header derivation instance from
the governing-elements table alone.

In the ladder's manner: the table is the governing record; the
generator reads only the table, verifies its digest, extracts the
element bindings (rows only where standing is in force, class and role
read per KV from its own record, the role in force derived at render,
the header holding no state), and emits header_instance.py with those
bindings baked in and the table digest pinned. The instance refuses to
face a chain that does not replay. Standard library only.
"""
import hashlib, json, sys

def canon(o):
    return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)

def dig(o):
    return "sha256:" + hashlib.sha256(canon(o).encode()).hexdigest()

def table_digest_of(t):
    body = {"spec_id": t["spec"],
            "aspects": [{"aspect": a["aspect"],
                         **({"params": a["params"]} if "params" in a else {}),
                         "rows": [r["row_digest"] for r in a["rows"]]}
                        for a in t["aspects"]]}
    return dig(body)

INSTANCE_TEMPLATE = '''#!/usr/bin/env python3
"""Header instance - GENERATED from header_table_gen01.json by
generate_header.py. Do not edit by hand; regenerate from the table.
Table digest pinned: __TABLE_DIGEST__
"""
import hashlib, json, os

TABLE_DIGEST = __TABLE_DIGEST_JSON__
ELEMENT_DIGESTS = __ELEMENT_DIGESTS_JSON__

def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

def sha(o):
    return hashlib.sha256(canon(o).encode()).hexdigest()

def entry_hash(seq, prev, payload):
    return sha({"seq": seq, "prev": prev, "payload": payload})

def load_chain(path):
    entries = []
    if os.path.exists(path):
        for line in open(path):
            line = line.strip()
            if line:
                entries.append(json.loads(line))
    return entries

def verify_chain(entries):
    prev = "GENESIS"
    for i, e in enumerate(entries, 1):
        if e["seq"] != i or e["prev"] != prev:
            return False
        if e["hash"] != entry_hash(e["seq"], e["prev"], e["payload"]):
            return False
        prev = e["hash"]
    return True

def standing_in(entries, holder):
    """Membership derivation over one KV's own record (the membership
    grammar): the latest governing entry decides; a grant in force
    gives MEMBER with its role; refusal, revoke, knock-only give their
    standings; nothing gives UNKNOWN."""
    state, role = "UNKNOWN", None
    for e in entries:
        p = e["payload"]
        if p.get("member") != holder:
            continue
        k = p.get("kind")
        if k == "KNOCK":
            if state == "UNKNOWN":
                state = "KNOCKED"
        elif k == "MEMBER_GRANT":
            state, role = "MEMBER", p["role"]
        elif k == "ADMISSION_REFUSAL":
            state, role = "REFUSED", None
        elif k == "MEMBER_REVOKE":
            state, role = "REVOKED", None
    return state, role

class HeaderInstance:
    """The header as a derivation surface.

    Faced with an ordered set of KV records, render(holder, selected)
    derives the dropdown rows (exactly the KVs where the holder's
    standing is in force: a grant in force, or ownership by nature of
    the holder's own KV) and the role in force (the selected KV's
    role), fresh from the records at every call. The instance holds no
    state between renders and writes to nothing.
    """
    def __init__(self, faced):
        # faced: ordered list of (label, chain_path)
        self.faced = []
        for label, path in faced:
            entries = load_chain(path)
            if not verify_chain(entries):
                raise ValueError("faced chain does not replay: " + path)
            g = entries[0]["payload"]
            if g.get("kind") != "KV_GENESIS":
                raise ValueError("faced chain does not open with KV_GENESIS: " + path)
            self.faced.append({"label": label, "kv": g["kv"],
                               "kv_class": g["kv_class"], "owner": g["owner"],
                               "entries": entries,
                               "head": entries[-1]["hash"]})

    def render(self, holder, selected_kv):
        rows, excluded = [], []
        for f in self.faced:
            if holder == f["owner"]:
                role, standing = "owner", "OWNER"
            else:
                standing, role = standing_in(f["entries"], holder)
            if standing in ("OWNER", "MEMBER"):
                rows.append({"kv": f["kv"], "class": f["kv_class"],
                             "role": role, "derived_from_head": f["head"]})
            else:
                excluded.append({"kv": f["kv"], "standing": standing})
        in_force = None
        for r in rows:
            if r["kv"] == selected_kv:
                in_force = r["role"]
        return {"holder": holder, "rows": rows, "excluded": excluded,
                "selected": selected_kv, "role_in_force": in_force}
'''

def generate(table_path, out_path):
    t = json.load(open(table_path))
    td = table_digest_of(t)
    if td != t["table_digest"]:
        raise SystemExit("table digest mismatch; generator refuses")
    element_digests = {}
    for a in t["aspects"]:
        for r in a["rows"]:
            element_digests[r["element"]] = r["row_digest"]
    src = (INSTANCE_TEMPLATE
           .replace("__TABLE_DIGEST__", td)
           .replace("__TABLE_DIGEST_JSON__", json.dumps(td))
           .replace("__ELEMENT_DIGESTS_JSON__",
                    json.dumps(element_digests, indent=1, sort_keys=True)))
    with open(out_path, "w") as f:
        f.write(src)
    return td

if __name__ == "__main__":
    table = sys.argv[1] if len(sys.argv) > 1 else "header_table_gen01.json"
    out = sys.argv[2] if len(sys.argv) > 2 else "header_instance.py"
    print("generated", out, "from table", generate(table, out))
