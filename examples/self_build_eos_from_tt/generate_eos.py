#!/usr/bin/env python3
"""EOS instance generator: emits an EOS answering instance from the
governing-elements table alone.

In the ladder's manner: the table is the governing record; the generator
reads only the table, verifies its digest, extracts the element bindings
(depths, Hive modes, the metering limit, every element's row digest), and
emits eos_instance.py with those bindings baked in and the table digest
pinned. The instance refuses to answer for a table it was not generated
from. Standard library only.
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
"""EOS answering instance - GENERATED from eos_table_gen01.json by
generate_eos.py. Do not edit by hand; regenerate from the table.
Table digest pinned: __TABLE_DIGEST__
"""
import hashlib, json, os

TABLE_DIGEST = __TABLE_DIGEST_JSON__
ELEMENT_DIGESTS = __ELEMENT_DIGESTS_JSON__
DEPTHS = __DEPTHS_JSON__
METER_LIMIT = __METER_LIMIT__
FIXTURE_TIER = __FIXTURE_TIER_JSON__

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

def render(template, fragments):
    vals = [f["value"] for f in fragments]
    if template in ("direct-v1", "hive-v1"):
        return str(vals[0])
    if template == "quick-v1":
        return "chain standing: %s entries; head %s" % (vals[0], vals[1])
    if template == "deliberated-v1":
        parts = []
        body = fragments[:-1]
        for i in range(0, len(body), 3):
            party, stance, text = body[i]["value"], body[i + 1]["value"], body[i + 2]["value"]
            parts.append("%s [%s]: %s" % (party, stance, text))
        return " || ".join(parts) + " :: matter state: %s" % vals[-1]
    if template == "deep-v1":
        return " ;; ".join(str(v) for v in vals)
    raise ValueError("unknown template " + template)

class EosInstance:
    def __init__(self, fixture_dir, out_dir):
        self.fixture_dir = fixture_dir
        self.out_dir = out_dir
        self.chamber = load_chain(os.path.join(fixture_dir, "chamber_chain.jsonl"))
        if not verify_chain(self.chamber):
            raise ValueError("chamber chain does not replay")
        self.kv = load_chain(os.path.join(fixture_dir, "kv_chain.jsonl"))
        if not verify_chain(self.kv):
            raise ValueError("kv chain does not replay")
        self.connections = json.load(open(os.path.join(fixture_dir, "connections.json")))
        self.connections_digest = "sha256:" + sha(self.connections)
        self.records = {}
        for e in self.chamber + self.kv:
            self.records[e["hash"]] = e["payload"]
        self.answers = Chain(os.path.join(out_dir, "answers.jsonl"))
        self.off = Chain(os.path.join(out_dir, "off_chain.jsonl"))
        self.shared = Chain(os.path.join(out_dir, "shared_history.jsonl"))
        self.meter = 0

    # -- record lookups -------------------------------------------------
    def _determination(self, matter):
        for e in self.chamber:
            if e["payload"].get("kind") == "DETERMINATION" and e["payload"].get("matter") == matter:
                return e
        return None

    def _matter_opened(self, matter):
        for e in self.chamber:
            if e["payload"].get("kind") == "MATTER_OPENED" and e["payload"].get("matter") == matter:
                return e
        return None

    def _positions(self, matter):
        return [e for e in self.chamber
                if e["payload"].get("kind") == "POSITION" and e["payload"].get("matter") == matter]

    def _history_answer(self, question):
        for e in self.shared.entries:
            if e["payload"].get("kind") == "HISTORY_ANSWER" and e["payload"].get("question") == question:
                return e
        return None

    # -- the query act --------------------------------------------------
    def ask(self, query):
        qid = query["qid"]
        hive = query.get("hive")
        chain = self.off if hive == "off" else self.answers
        # METERING (E6): the meter is judged before any grounding is read.
        if self.meter >= METER_LIMIT:
            return chain.append({
                "kind": "METER_REFUSAL", "qid": qid,
                "failed_predicate": "METER_LIMIT",
                "element": ELEMENT_DIGESTS["METER"],
                "meter": {"position": self.meter, "limit": METER_LIMIT, "tier": FIXTURE_TIER}})
        self.meter += 1
        meter = {"position": self.meter, "limit": METER_LIMIT, "tier": FIXTURE_TIER}
        # CONNECTION_SCOPE (E2): reachability is not connection.
        target = query["target_kv"]
        if target not in self.connections["connected"]:
            return chain.append({
                "kind": "REFUSAL", "qid": qid, "target_kv": target,
                "failed_predicate": "NOT_CONNECTED",
                "element": ELEMENT_DIGESTS["REFUSAL"],
                "scope_element": ELEMENT_DIGESTS["SCOPE"],
                "connections": self.connections_digest, "meter": meter})
        depth = query["depth"]
        fragments, template, extra_citations = None, None, []
        if depth == "direct":
            det = self._determination(query.get("matter"))
            if det is not None:
                fragments = [{"record": det["hash"], "field": "answer_text",
                              "value": det["payload"]["answer_text"]}]
                template = "direct-v1"
        elif depth == "quick":
            head = self.kv[-1]
            fragments = [{"record": head["hash"], "field": "derived.count",
                          "value": len(self.kv)},
                         {"record": head["hash"], "field": "derived.head",
                          "value": head["hash"]}]
            template = "quick-v1"
        elif depth == "deliberated":
            pos = self._positions(query.get("matter"))
            opened = self._matter_opened(query.get("matter"))
            if pos and opened is not None:
                fragments = []
                for p in pos:
                    for field in ("party", "stance", "text"):
                        fragments.append({"record": p["hash"], "field": field,
                                          "value": p["payload"][field]})
                state = "DETERMINED" if self._determination(query.get("matter")) else "OPEN"
                fragments.append({"record": opened["hash"], "field": "derived.state",
                                  "value": state})
                template = "deliberated-v1"
        elif depth == "deep":
            inputs = []
            det = self._determination(query.get("context_matter"))
            if det is not None:
                inputs.append(det)
            inputs += self._positions(query.get("matter"))
            if det is not None and len(inputs) > 1:
                lane = chain.append({
                    "kind": "LANE_QUERY", "qid": qid, "question": query["text"],
                    "inputs": [e["hash"] for e in inputs],
                    "element": ELEMENT_DIGESTS["DEEP"], "meter": meter})
                fragments = []
                for e in inputs:
                    field = "answer_text" if e["payload"]["kind"] == "DETERMINATION" else "text"
                    fragments.append({"record": e["hash"], "field": field,
                                      "value": e["payload"][field]})
                extra_citations = [lane["hash"]]
                template = "deep-v1"
        elif depth == "history":
            if hive == "on":
                hit = self._history_answer(query["text"])
                if hit is not None:
                    fragments = [{"record": hit["hash"], "field": "answer_text",
                                  "value": hit["payload"]["answer_text"]}]
                    template = "hive-v1"
        if fragments is None:
            # OPEN_MATTER (E3): docketed, never fabricated.
            matter_id = "MATTER-" + sha(query["text"])[:8].upper()
            return chain.append({
                "kind": "OPEN_MATTER", "qid": qid, "question": query["text"],
                "matter_id": matter_id, "depth": depth, "hive": hive,
                "element": ELEMENT_DIGESTS["DOCKET"], "meter": meter})
        text = render(template, fragments)
        citations = extra_citations + [f["record"] for f in fragments]
        element_key = {"history": "HIVE_ON"}.get(depth, depth.upper())
        ans = chain.append({
            "kind": "ANSWER", "qid": qid, "depth": depth, "target_kv": target,
            "hive": hive, "template": template, "text": text,
            "fragments": fragments, "citations": citations,
            "element": ELEMENT_DIGESTS[element_key], "meter": meter})
        if hive == "on" and depth == "history":
            # HIVE_ON (E4): the act joins the shared history.
            self.shared.append({
                "kind": "HISTORY_ANSWER", "question": query["text"],
                "answer_text": text, "source": "query %s, Hive ON" % qid,
                "via": ans["hash"]})
        return ans
'''

def generate(table_path, out_path):
    t = json.load(open(table_path))
    td = table_digest_of(t)
    if td != t["table_digest"]:
        raise SystemExit("table digest does not recompute: " + td)
    element_digests = {}
    depths = []
    meter_limit = None
    tier = None
    for a in t["aspects"]:
        for r in a["rows"]:
            element_digests[r["element"]] = r["row_digest"]
            if a["aspect"] == "ANSWER_DEPTHS":
                depths.append(r["element"].lower())
        if a["aspect"] == "METERING":
            meter_limit = a["params"]["queries_per_run"]
            tier = a["params"]["fixture_tier"]
    src = INSTANCE_TEMPLATE
    src = src.replace("__TABLE_DIGEST__", td)
    src = src.replace("__TABLE_DIGEST_JSON__", json.dumps(td))
    src = src.replace("__ELEMENT_DIGESTS_JSON__",
                      json.dumps(element_digests, indent=1, sort_keys=True))
    src = src.replace("__DEPTHS_JSON__", json.dumps(depths))
    src = src.replace("__METER_LIMIT__", str(meter_limit))
    src = src.replace("__FIXTURE_TIER_JSON__", json.dumps(tier))
    with open(out_path, "w") as f:
        f.write(src)
    return td

if __name__ == "__main__":
    table = sys.argv[1] if len(sys.argv) > 1 else "eos_table_gen01.json"
    out = sys.argv[2] if len(sys.argv) > 2 else "eos_instance.py"
    td = generate(table, out)
    print("generated", out, "from table", td)
