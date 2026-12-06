#!/usr/bin/env python3
"""Payments instance generator: emits a payments instance from the
governing-elements table alone.

In the ladder's manner: the table is the governing record; the
generator reads only the table, verifies its digest, extracts the
element bindings (a purchase only against a standing estimate and
within its amount; a verify_membership binding only on a settled
payment pair; a free-tier transfer only within the derived allowance;
refused acts appending nothing), and emits payments_instance.py with
those bindings baked in and the table digest pinned. The instance
refuses to face a chain that does not replay. Standard library only.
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
"""Payments instance - GENERATED from payments_table_gen01.json by
generate_payments.py. Do not edit by hand; regenerate from the table.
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

class PaymentsInstance:
    """Payments in a KV, as receipted acts on the KV's own chain.

    The act methods enforce the table's gates at the append: a purchase
    only against a standing estimate and within its amount, a
    verify_membership binding only on a settled payment pair, a
    free-tier transfer only within the remaining derived allowance.
    A refused act appends nothing and returns its code. Every standing
    (estimate standing, binding standing, remaining allowance,
    containment) is a derivation over the chain at query time; nothing
    is stored but the entries themselves.
    """
    def __init__(self, path):
        self.path = path
        self.entries = []
        if os.path.exists(path):
            for line in open(path):
                line = line.strip()
                if line:
                    self.entries.append(json.loads(line))
        if not self.entries:
            raise ValueError("payments chain is empty: " + path)
        if not self.verify():
            raise ValueError("payments chain does not replay: " + path)
        g = self.entries[0]["payload"]
        if g.get("kind") != "KV_GENESIS":
            raise ValueError("payments chain does not open with KV_GENESIS: " + path)
        self.kv = g["kv"]
        self.owner = g["owner"]

    @classmethod
    def create(cls, path, kv, kv_class, owner):
        if os.path.exists(path):
            raise ValueError("chain already exists: " + path)
        payload = {"kind": "KV_GENESIS", "kv": kv, "kv_class": kv_class,
                   "owner": owner}
        entry = {"seq": 1, "prev": "GENESIS", "payload": payload,
                 "hash": entry_hash(1, "GENESIS", payload)}
        with open(path, "w") as f:
            f.write(canon(entry) + "\\n")
        return cls(path)

    def verify(self):
        prev = "GENESIS"
        for i, e in enumerate(self.entries, 1):
            if e["seq"] != i or e["prev"] != prev:
                return False
            if e["hash"] != entry_hash(e["seq"], e["prev"], e["payload"]):
                return False
            prev = e["hash"]
        return True

    def _append(self, payload):
        seq = len(self.entries) + 1
        prev = self.entries[-1]["hash"]
        entry = {"seq": seq, "prev": prev, "payload": payload,
                 "hash": entry_hash(seq, prev, payload)}
        with open(self.path, "a") as f:
            f.write(canon(entry) + "\\n")
        self.entries.append(entry)
        return ("APPENDED", entry)

    def _find(self, kind, key, value):
        for e in self.entries:
            p = e["payload"]
            if p.get("kind") == kind and p.get(key) == value:
                return e
        return None

    # --- derivations (query time, from the chain alone) ---

    def estimate_state(self, estimate_id):
        est = self._find("ESTIMATE", "estimate_id", estimate_id)
        if est is None:
            return None
        for e in self.entries:
            p = e["payload"]
            if p.get("kind") == "PURCHASE" and p.get("cites") == est["hash"]:
                return ("CONSUMED", p["purchase_id"])
        return ("STANDING", None)

    def binding_standing(self, member):
        for e in self.entries:
            p = e["payload"]
            if p.get("kind") == "VERIFY_BINDING" and p.get("member") == member:
                return ("BOUND", p["cites_settlement"])
        return ("UNBOUND", None)

    def allowance_remaining(self, holder):
        remaining = 0
        for e in self.entries:
            p = e["payload"]
            if p.get("kind") == "ALLOWANCE_GRANT" and p.get("holder") == holder:
                remaining += p["amount"]
            elif (p.get("kind") == "TRANSFER" and p.get("tier") == "free"
                    and p.get("from") == holder):
                remaining -= p["amount"]
        return remaining

    def containment_audit(self):
        """Re-derive every purchase on the chain against the estimate
        it cites: the estimate exists earlier, was unconsumed before
        the purchase, and its amount contains the purchase amount."""
        out = []
        consumed = set()
        by_hash = {e["hash"]: e for e in self.entries}
        for e in self.entries:
            p = e["payload"]
            if p.get("kind") != "PURCHASE":
                continue
            est = by_hash.get(p.get("cites"))
            ok = (est is not None
                  and est["payload"].get("kind") == "ESTIMATE"
                  and est["seq"] < e["seq"]
                  and p["cites"] not in consumed
                  and p["amount"] <= est["payload"]["amount"])
            if ok:
                consumed.add(p["cites"])
            out.append((p["purchase_id"], ok))
        return out

    def state_snapshot(self):
        estimates, purchases, bindings, holders = {}, [], {}, set()
        for e in self.entries:
            p = e["payload"]
            k = p.get("kind")
            if k == "ESTIMATE":
                estimates[p["estimate_id"]] = None
            elif k == "ALLOWANCE_GRANT":
                holders.add(p["holder"])
            elif k == "TRANSFER" and p.get("tier") == "free":
                holders.add(p["from"])
        for eid in estimates:
            state, by = self.estimate_state(eid)
            estimates[eid] = {"state": state, "consumed_by": by}
        for e in self.entries:
            p = e["payload"]
            if p.get("kind") == "PURCHASE":
                purchases.append({"purchase_id": p["purchase_id"],
                                  "amount": p["amount"], "unit": p["unit"],
                                  "cites_estimate": p["estimate_id"]})
            elif p.get("kind") == "VERIFY_BINDING":
                bindings[p["member"]] = "BOUND"
        allowances = {h: self.allowance_remaining(h) for h in sorted(holders)}
        return {"kv": self.kv, "estimates": estimates,
                "purchases": purchases, "bindings": bindings,
                "allowances": allowances,
                "containment": dict(self.containment_audit())}

    # --- acts (the gates are the table's) ---

    def estimate(self, estimate_id, by, buyer, scope, amount, unit):
        return self._append({"kind": "ESTIMATE", "estimate_id": estimate_id,
                             "by": by, "buyer": buyer, "scope": scope,
                             "amount": amount, "unit": unit})

    def purchase(self, purchase_id, buyer, seller, amount, estimate_id):
        est = self._find("ESTIMATE", "estimate_id", estimate_id)
        if est is None:
            return ("REFUSED", "NO_ESTIMATE")
        state, _by = self.estimate_state(estimate_id)
        if state == "CONSUMED":
            return ("REFUSED", "ESTIMATE_CONSUMED")
        if amount > est["payload"]["amount"]:
            return ("REFUSED", "CONTAINMENT_BREACH")
        return self._append({"kind": "PURCHASE", "purchase_id": purchase_id,
                             "buyer": buyer, "seller": seller,
                             "amount": amount,
                             "unit": est["payload"]["unit"],
                             "estimate_id": estimate_id,
                             "cites": est["hash"]})

    def payment(self, payment_id, payer, payee, amount, unit, purpose, for_member):
        return self._append({"kind": "PAYMENT", "payment_id": payment_id,
                             "payer": payer, "payee": payee, "amount": amount,
                             "unit": unit, "purpose": purpose,
                             "for_member": for_member})

    def settlement(self, payment_id, by):
        pay = self._find("PAYMENT", "payment_id", payment_id)
        if pay is None:
            return ("REFUSED", "UNKNOWN_PAYMENT")
        return self._append({"kind": "SETTLEMENT", "payment_id": payment_id,
                             "by": by, "cites": pay["hash"]})

    def verify_binding(self, verifier, member, kv, payment_id):
        pay = self._find("PAYMENT", "payment_id", payment_id)
        if pay is None:
            return ("REFUSED", "UNKNOWN_PAYMENT")
        stl = None
        for e in self.entries:
            p = e["payload"]
            if p.get("kind") == "SETTLEMENT" and p.get("cites") == pay["hash"]:
                stl = e
        if stl is None:
            return ("REFUSED", "PAYMENT_NOT_SETTLED")
        return self._append({"kind": "VERIFY_BINDING", "verifier": verifier,
                             "member": member, "kv": kv,
                             "cites_settlement": stl["hash"],
                             "cites_payment": pay["hash"]})

    def allowance_grant(self, holder, amount, by):
        return self._append({"kind": "ALLOWANCE_GRANT", "holder": holder,
                             "amount": amount, "by": by})

    def transfer_free(self, from_holder, to, amount):
        if amount > self.allowance_remaining(from_holder):
            return ("REFUSED", "ALLOWANCE_EXCEEDED")
        return self._append({"kind": "TRANSFER", "from": from_holder,
                             "to": to, "amount": amount, "tier": "free"})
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
    table = sys.argv[1] if len(sys.argv) > 1 else "payments_table_gen01.json"
    out = sys.argv[2] if len(sys.argv) > 2 else "payments_instance.py"
    print("generated", out, "from table", generate(table, out))
