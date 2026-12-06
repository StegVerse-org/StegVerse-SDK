#!/usr/bin/env python3
"""Messaging instance - GENERATED from messaging_table_gen01.json by
generate_messaging.py. Do not edit by hand; regenerate from the table.
Table digest pinned: sha256:d3e14a9a2001e02c65fe4cf7760b7efb97ae02dd02a5dfffb557cc5a04fe5787
"""
import hashlib, json, os

TABLE_DIGEST = "sha256:d3e14a9a2001e02c65fe4cf7760b7efb97ae02dd02a5dfffb557cc5a04fe5787"
ELEMENT_DIGESTS = {
 "BODY_DIGEST": "sha256:3a1897f6a84808c86bfeda64ac3a059d42da8cac0368697e9c89a931a93fa2f1",
 "DELIVERY_PAIR": "sha256:45325c5edde2951b4c695ccd3a2c28b03e88360e2ea2ef732178eaa045c2668f",
 "MEMBER_RECEIVE": "sha256:db452cb8baa15e4526ccc719717cfecb2d1f9f3020b2af26778c5c5c9db02de3",
 "MEMBER_SEND": "sha256:bd5b261eef3d852cfdf93de36167d87c0d300cca7d035639ec8c15d722ac4e57",
 "ORDER": "sha256:a1b526e0eef891a24b9d2459c2105d2cdc08777a2bd4efc7490eb4727c81ef8d",
 "READ_VIEW": "sha256:bbf2580c5d7baebf2874bf82c6e82b46d9cd0713b471490f83456d4a6abc30f5",
 "SEND_ACT": "sha256:41ce84e1f3e93a7e7a8338cea39ed381d38eb5c8e760b49a275e5bccd1190239"
}

def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

def sha(o):
    return hashlib.sha256(canon(o).encode()).hexdigest()

def entry_hash(seq, prev, payload):
    return sha({"seq": seq, "prev": prev, "payload": payload})

def body_digest(body):
    return "sha256:" + hashlib.sha256(body.encode()).hexdigest()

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

class MessagingInstance:
    """Direct messages as receipted acts on one KV chain.

    Membership is derived from the chain's MEMBER_GRANT entries at the
    moment of each act. A send appends a SEND entry (body digest only)
    and, immediately after it, its DELIVERY pair. Reading is a
    derivation: inbox() replays the chain and collects the SEND entries
    addressed to the member, verifying each body against its digest.
    Bodies are KV content held off the chain, addressed by digest.
    """
    def __init__(self, chain_path, content_dir):
        self.chain = Chain(chain_path)
        self.content_dir = content_dir
        os.makedirs(content_dir, exist_ok=True)

    def members(self):
        return {e["payload"]["member"] for e in self.chain.entries
                if e["payload"].get("kind") == "MEMBER_GRANT"}

    def _refusal(self, party, role):
        return {"kind": "REFUSAL", "failed_predicate": "NOT_A_MEMBER",
                "party": party, "party_role": role}

    def send_dm(self, sender, recipient, body):
        members = self.members()
        if sender not in members:
            return self._refusal(sender, "sender")
        if recipient not in members:
            return self._refusal(recipient, "recipient")
        bd = body_digest(body)
        cpath = os.path.join(self.content_dir, bd.split(":", 1)[1] + ".txt")
        if not os.path.exists(cpath):
            with open(cpath, "w") as f:
                f.write(body)
        act = self.chain.append({"kind": "SEND", "from": sender,
                                 "to": recipient, "body_digest": bd})
        pair = self.chain.append({"kind": "DELIVERY", "of": act["hash"],
                                  "to": recipient})
        return {"kind": "SENT", "act": act["hash"], "delivery": pair["hash"],
                "body_digest": bd}

    def inbox(self, member):
        """The read view: derived at query time from the chain alone.
        Appends nothing; cites the chain head it was derived from."""
        pairs = {e["payload"]["of"]: e for e in self.chain.entries
                 if e["payload"].get("kind") == "DELIVERY"}
        view = []
        for e in self.chain.entries:
            p = e["payload"]
            if p.get("kind") != "SEND" or p.get("to") != member:
                continue
            if e["hash"] not in pairs:
                raise ValueError("unpaired SEND at seq %d" % e["seq"])
            bd = p["body_digest"]
            cpath = os.path.join(self.content_dir, bd.split(":", 1)[1] + ".txt")
            body = open(cpath).read()
            if body_digest(body) != bd:
                raise ValueError("body digest mismatch at seq %d" % e["seq"])
            view.append({"seq": e["seq"], "from": p["from"], "body": body,
                         "body_digest": bd, "send": e["hash"],
                         "delivery": pairs[e["hash"]]["hash"]})
        return {"member": member, "derived_from_head": self.chain.head,
                "messages": view}
