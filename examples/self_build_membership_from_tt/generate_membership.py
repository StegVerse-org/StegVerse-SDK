#!/usr/bin/env python3
"""Membership instance generator: emits a membership instance from the
governing-elements table alone.

In the ladder's manner: the table is the governing record; the generator
reads only the table, verifies its digest, extracts the element bindings
(unconditional knock ingress, admission as the owner's determination,
the grant as the only membership, standing derived at query time), and
emits membership_instance.py with those bindings baked in and the table
digest pinned. The instance refuses to operate on a chain that does not
replay. Standard library only.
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
"""Membership instance - GENERATED from membership_table_gen01.json by
generate_membership.py. Do not edit by hand; regenerate from the table.
Table digest pinned: __TABLE_DIGEST__
"""
import hashlib, json, os

TABLE_DIGEST = __TABLE_DIGEST_JSON__
ELEMENT_DIGESTS = __ELEMENT_DIGESTS_JSON__
ROLES = ("member", "co_owner", "administrator", "employee")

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

class Chain:
    """Append-only hash-linked receipt chain (the anchor hash rule)."""
    def __init__(self, path):
        self.path = path
        self.entries = load_chain(path)
        if not verify_chain(self.entries):
            raise ValueError("chain does not replay: " + path)
        self.head = self.entries[-1]["hash"] if self.entries else "GENESIS"

    def append(self, payload):
        seq = len(self.entries) + 1
        h = entry_hash(seq, self.head, payload)
        e = {"seq": seq, "prev": self.head, "payload": payload, "hash": h}
        with open(self.path, "a") as f:
            f.write(canon(e) + "\\n")
        self.entries.append(e)
        self.head = h
        return e

class MembershipInstance:
    """Affiliation on one org chain.

    A knock is an input act: unconditional, recorded, changing no
    standing. Admission is the org owner's governed determination after
    input, answering a standing knock by hash, and issues either as a
    MEMBER_GRANT (the only form membership takes) or as an
    ADMISSION_REFUSAL of record. A later grant supersedes the role; a
    MEMBER_REVOKE ends the membership. Standing is derived at query
    time from the chain alone and appends nothing.
    """
    def __init__(self, chain_path):
        self.chain = Chain(chain_path)
        genesis = self.chain.entries[0]["payload"]
        if genesis.get("kind") != "ORG_GENESIS":
            raise ValueError("chain does not open with ORG_GENESIS")
        self.org = genesis["org"]
        self.owner = genesis["owner"]

    def knock(self, member):
        e = self.chain.append({"kind": "KNOCK", "member": member})
        return {"kind": "KNOCKED", "knock": e["hash"]}

    def _standing_knock(self, member):
        knock = None
        for e in self.chain.entries:
            if e["payload"].get("kind") == "KNOCK" and e["payload"].get("member") == member:
                knock = e
        return knock

    def _gate(self, actor, member):
        """Returns (refusal, knock): exactly one of the two is not None."""
        if actor != self.owner:
            return {"kind": "REFUSAL", "failed_predicate": "NOT_OWNER", "party": actor}, None
        knock = self._standing_knock(member)
        if knock is None:
            return {"kind": "REFUSAL", "failed_predicate": "NO_KNOCK", "party": member}, None
        return None, knock

    def admit(self, actor, member, role):
        refusal, gate = self._gate(actor, member)
        if refusal is not None:
            return refusal
        if role not in ROLES:
            return {"kind": "REFUSAL", "failed_predicate": "UNKNOWN_ROLE", "party": role}
        e = self.chain.append({"kind": "MEMBER_GRANT", "member": member,
                               "org": self.org, "role": role,
                               "answers": gate["hash"], "by": actor})
        return {"kind": "GRANTED", "grant": e["hash"], "role": role}

    def decline(self, actor, member):
        refusal, gate = self._gate(actor, member)
        if refusal is not None:
            return refusal
        e = self.chain.append({"kind": "ADMISSION_REFUSAL", "member": member,
                               "answers": gate["hash"], "by": actor})
        return {"kind": "REFUSED", "refusal": e["hash"]}

    def revoke(self, actor, member):
        if actor != self.owner:
            return {"kind": "REFUSAL", "failed_predicate": "NOT_OWNER", "party": actor}
        if not self.standing(member)["member"]:
            return {"kind": "REFUSAL", "failed_predicate": "NOT_A_MEMBER", "party": member}
        e = self.chain.append({"kind": "MEMBER_REVOKE", "member": member, "by": actor})
        return {"kind": "REVOKED", "revoke": e["hash"]}

    def standing(self, member):
        """Derived at query time from the chain alone. Appends nothing."""
        state, role, governing = "UNKNOWN", None, None
        for e in self.chain.entries:
            p = e["payload"]
            if p.get("member") != member:
                continue
            k = p.get("kind")
            if k == "KNOCK":
                if state == "UNKNOWN":
                    state = "KNOCKED"
            elif k == "MEMBER_GRANT":
                state, role, governing = "MEMBER", p["role"], e["hash"]
            elif k == "ADMISSION_REFUSAL":
                state, role, governing = "REFUSED", None, e["hash"]
            elif k == "MEMBER_REVOKE":
                state, role, governing = "REVOKED", None, e["hash"]
        return {"member_name": member, "standing": state,
                "member": state == "MEMBER", "role": role,
                "governing_entry": governing,
                "derived_from_head": self.chain.head}

    def roster(self):
        names = []
        for e in self.chain.entries:
            m = e["payload"].get("member")
            if m and m not in names:
                names.append(m)
        return {m: self.standing(m) for m in names}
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
    table = sys.argv[1] if len(sys.argv) > 1 else "membership_table_gen01.json"
    out = sys.argv[2] if len(sys.argv) > 2 else "membership_instance.py"
    print("generated", out, "from table", generate(table, out))
