#!/usr/bin/env python3
"""Header instance - GENERATED from header_table_gen01.json by
generate_header.py. Do not edit by hand; regenerate from the table.
Table digest pinned: sha256:5199df1fa545456e109901e154ecbdbc2a42328b53b365bfd36c97fecbfbb9d0
"""
import hashlib, json, os

TABLE_DIGEST = "sha256:5199df1fa545456e109901e154ecbdbc2a42328b53b365bfd36c97fecbfbb9d0"
ELEMENT_DIGESTS = {
 "AFFILIATED_ROWS": "sha256:17d4a1c30391e5e28025884b4631d72680dc4be39151cbd090d72b899f1a2843",
 "CLASS_AND_ROLE": "sha256:21cfbe6e10a0a11ac5785b31a23ec919a946741754ad7356dc9a7b4c481b3b0f",
 "HEADER_HOLDS_NOTHING": "sha256:a62e5fba0d5689981234df939da17f978df9c7d452e66f8da1a6b5019c41ef8d",
 "IN_FORCE_DERIVATION": "sha256:7dd5050f70e083e424a1595794fa2c6a7b0b21cebee7404f3ac7e7fe29898eb6",
 "NO_ROW_WITHOUT_STANDING": "sha256:0c57fa2fff7aec49a576284710605e1b3ae425f7bbd028ccfeb87038e5bae5aa",
 "ROLE_BY_RELATIONSHIP": "sha256:148fcb8eee8b29d5404be06d2a524d1b083c1a0cd7662cb3d8e6c6dec4ccdf6e",
 "SELECTION_IS_VIEW": "sha256:f2faee018e952c9e1e515d662325920a307dd7f24baaa2be7040792f87f7b2ad"
}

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
