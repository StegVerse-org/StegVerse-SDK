#!/usr/bin/env python3
"""Membership instance - GENERATED from membership_table_gen01.json by
generate_membership.py. Do not edit by hand; regenerate from the table.
Table digest pinned: sha256:90ca759dccbf3de934ddf387ee01625caf2cd2b4fc6da74d0346d1a3e8b797fc
"""
import hashlib, json, os

TABLE_DIGEST = "sha256:90ca759dccbf3de934ddf387ee01625caf2cd2b4fc6da74d0346d1a3e8b797fc"
ELEMENT_DIGESTS = {
 "ADMISSION_DETERMINATION": "sha256:88e76e71550927159a79336844ab1862bc4a56aea39cf4ad853057ba15a03116",
 "GRANT_ACT": "sha256:48d0ccab14a2070e36343c667013b4f1bd28f966e29604994090bc3189c09615",
 "KNOCK_ACT": "sha256:ba038c766e541167ce2f3a4c7de07cc1ea0c383460aa9d4da634ef0f5b2aeb2d",
 "KNOCK_EFFECT": "sha256:ee2d2f155e2ea454d52a7cd1bed29bc6f59db6fead13c986b6871cea8b9a4453",
 "REFUSAL_RECORD": "sha256:059fa8a917e255b7bcdbeaaa50684fdbe4f483728afc4f31debb050e35aca195",
 "ROLE_IN_RELATIONSHIP": "sha256:5b9498f46fb90d4b8151f02e1060e69c7b97e89913654ef703920c53e65e4526",
 "ROLE_SUPERSESSION": "sha256:ab632e066af44d14944c47483c520111d6078cd72a0fa8f3ac2e63299efe29fd",
 "STANDING_DERIVED": "sha256:85839b9388a0248a9bb7650a61ad5d7c4209ba087fb0f7e530e8192f85444b68"
}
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
            f.write(canon(e) + "\n")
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
