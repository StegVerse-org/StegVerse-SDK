#!/usr/bin/env python3
"""EOS answering instance - GENERATED from eos_table_gen01.json by
generate_eos.py. Do not edit by hand; regenerate from the table.
Table digest pinned: sha256:f7e07d881a7cb3f30e528b50f21c805cd3daaeceb4d2d32baaeae2cbed82150d
"""
import hashlib, json, os

TABLE_DIGEST = "sha256:f7e07d881a7cb3f30e528b50f21c805cd3daaeceb4d2d32baaeae2cbed82150d"
ELEMENT_DIGESTS = {
 "CITATION": "sha256:a3e81c6db31f8a7c1b83826b62dc8bda1f3aa7bd929edcf7991ac7bb4113086c",
 "DEEP": "sha256:c8de3df592232750310b05346ddc785daa206bdb804127c3ef6cdf0996156a26",
 "DELIBERATED": "sha256:4f2bab93046223fef735f258b846de4a7c6336d4b08f0ea8d26b110964a85277",
 "DIRECT": "sha256:d6d724db9a163f8850222d2c47d247fcd6b6122b5bfa1927a4db1def77920b12",
 "DOCKET": "sha256:c510e44d5efa5612f849fbfeb5015884a54423e2d566200758e209b41f8424c0",
 "GROUNDING_SOURCE": "sha256:38deaa7305df2f4d3c7d9ebdc6ca32238633aed75f445e872834510c1d87217c",
 "HIVE_OFF": "sha256:2f83d66afba40ae561ad6e920ab8b34ef560e092c6bc87c7bc8de416356f4cef",
 "HIVE_ON": "sha256:b245194db918959640fe68cc08c74da898b5e281d1211e88e1b8c5af0c01882d",
 "METER": "sha256:48d368cf7b43ae0a4f4391363192c689ea88514db836fcf97796cc81554d8101",
 "QUICK": "sha256:6d5d8dfdd37b389649db8f3a9c5eca3fdc209cc180a4b33671df105c974c3d52",
 "REFUSAL": "sha256:162f368f12420fca0d04994e2650e28af7d86ecb2ceabb6288f16a0d6cdef529",
 "SCOPE": "sha256:cfb658ae7ab610059e595d41db7c8e81c4dd2bfb91c927e22c4cddd17bcc4703",
 "STANDING": "sha256:220c549be9983b8208b711e926fb3a53877af9f82a269cfedb61d9e07077b12f"
}
DEPTHS = ["direct", "quick", "deliberated", "deep"]
METER_LIMIT = 10
FIXTURE_TIER = "K1"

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
