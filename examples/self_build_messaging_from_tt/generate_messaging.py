#!/usr/bin/env python3
"""Messaging instance generator: emits a messaging instance from the
governing-elements table alone.

In the ladder's manner: the table is the governing record; the generator
reads only the table, verifies its digest, extracts the element bindings
(the pair rule, the membership gate, the read-derivation rule, the body
digest rule, every element's row digest), and emits messaging_instance.py
with those bindings baked in and the table digest pinned. The instance
refuses to operate on a chain that does not replay. Standard library
only.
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
"""Messaging instance - GENERATED from messaging_table_gen01.json by
generate_messaging.py. Do not edit by hand; regenerate from the table.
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
            f.write(canon(e) + "\\n")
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
    table = sys.argv[1] if len(sys.argv) > 1 else "messaging_table_gen01.json"
    out = sys.argv[2] if len(sys.argv) > 2 else "messaging_instance.py"
    print("generated", out, "from table", generate(table, out))
