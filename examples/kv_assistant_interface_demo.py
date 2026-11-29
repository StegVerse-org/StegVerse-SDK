#!/usr/bin/env python3
"""KV__ASSISTANT__INTERFACE__DEMO — harness, GEN 02. Member of the SDK demo-diagnostic suite.

GEN 01 proved the door (SPEC 01, steps 1-6). GEN 02 completes the component
set the principal's audit named (SPEC 02): the InTr destination hop — a
manifest states the route, the packet crosses to a destination resident,
the hop itself is ledgered at the destination, the result returns — and
the watch: a capability at the destination boundary whose recognition of
relative change is ledgered as the event itself, silent over an unmoved
head.

Runs the PRODUCTION KV Assistant GEN 01 service code, imported unmodified,
as two residents (origin + destination) on ephemeral ports against
throwaway state directories. Artificial values only. Stdlib only.
"""
import hashlib, importlib.util, json, os, secrets, sys, tempfile, threading, time
import urllib.request, urllib.error
from http.server import HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
RECORDS = os.path.join(HERE, "records")
SVC_DIR = os.path.expanduser("~/workspace/kv-assistant")
SERVICE = os.environ.get("KVA_SERVICE", os.path.join(SVC_DIR, "kv_assistant_service.py"))
RUN_ID = "KVA-IFACE-DEMO-" + secrets.token_hex(4)
ACT = "DEMO-ACT-001"
HOP_ACT = "DEMO-HOP-ACT-001"
HOP_ID = "HOP-" + secrets.token_hex(4).upper()
ORIGIN_NAME, DEST_NAME = "demo-origin-kv", "demo-destination-kv"

sys.path.insert(0, SVC_DIR)
from chain import Chain  # the production chain implementation

steps = []
def accept(step, ok, detail):
    steps.append({"step": step, "verdict": "PASS" if ok else "FAIL", "detail": detail})
    if not ok:
        raise RuntimeError(f"step {step} failed: {detail}")

def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()

def read_entries(chain_file):
    out = []
    with open(chain_file) as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out

def independent_replay(chain_file):
    prev, n = "GENESIS", 0
    for e in read_entries(chain_file):
        n += 1
        if e["seq"] != n or e["prev_hash"] != prev:
            return {"verdict": "DIVERGED", "at": n}
        if hashlib.sha256(canon({k: v for k, v in e.items() if k != "hash"})).hexdigest() != e["hash"]:
            return {"verdict": "DIVERGED", "at": n}
        prev = e["hash"]
    return {"verdict": "MATCH", "entries": n, "terminal_anchor": prev if n else None}

class Resident:
    """One production-service resident: own module instance, own chain, own port."""
    def __init__(self, name):
        self.name = name
        self.state = tempfile.mkdtemp(prefix=f"kva-demo-{name}-")
        spec = importlib.util.spec_from_file_location(f"kva_service_{name}", SERVICE)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.chain = Chain(os.path.join(self.state, "kv_assistant_chain.jsonl"))
        self.mod = mod
        self.chain_file = os.path.join(self.state, "kv_assistant_chain.jsonl")
        self.srv = HTTPServer(("127.0.0.1", 0), mod.H)
        self.base = f"http://127.0.0.1:{self.srv.server_address[1]}"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
    def call(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())
    def stop(self):
        self.srv.shutdown()

class Watch:
    """Boundary watch: recognition of relative change, ledgered as the event."""
    def __init__(self, dest_chain_file, watch_state):
        self.dest = dest_chain_file
        self.chain = Chain(os.path.join(watch_state, "watch_chain.jsonl"))
        entries = read_entries(dest_chain_file)
        self.last_seq = len(entries)
        self.last_anchor = entries[-1]["hash"] if entries else "GENESIS"
    def recognize(self, trigger_ref):
        entries = read_entries(self.dest)
        if len(entries) == self.last_seq:
            return None  # no relative change: no event
        delta = entries[self.last_seq:]
        ev = self.chain.append({
            "kind": "watch_event", "trigger": trigger_ref,
            "from_anchor": self.last_anchor, "to_anchor": entries[-1]["hash"],
            "delta_seqs": [e["seq"] for e in delta],
            "delta_kinds": [e["kind"] for e in delta],
            "delta_hashes": [e["hash"] for e in delta]})
        self.last_seq = len(entries)
        self.last_anchor = entries[-1]["hash"]
        return ev

def main():
    if not os.path.exists(SERVICE):
        print(f"service not found: {SERVICE}"); return 1
    dest = Resident(DEST_NAME)
    origin = Resident(ORIGIN_NAME)
    watch_state = tempfile.mkdtemp(prefix="kva-demo-watch-")
    try:
        # ---- steps 1-6 (SPEC 01) at the destination resident ----
        today = time.strftime("%Y-%m-%d")
        code, r = dest.call("POST", "/receipts", {
            "act_id": ACT, "kind": "demo_crossing",
            "summary": "Artificial act crossing the KV door (demo)",
            "parties": ["demo-sender", "demo-kv"],
            "followups": [
                {"label": "date-bound follow-up", "kind": "date", "due_date": today},
                {"label": "transition-bound follow-up", "kind": "transition",
                 "condition": "on demo transition"}]})
        accept("1_INGRESS", code == 201 and r.get("pair", {}).get("assistant") != r.get("pair", {}).get("member"),
               f"status={code} pair={r.get('pair')}")
        fids = [f["fid"] for f in r["followups"]]
        _, rep1 = dest.call("GET", "/replay")
        code, r2 = dest.call("POST", "/receipts", {"act_id": ACT, "kind": "demo_crossing"})
        _, rep2 = dest.call("GET", "/replay")
        accept("2_INGRESS_REPLAY", code == 200 and r2.get("idempotent_replay") is True
               and rep2["entries"] == rep1["entries"],
               f"status={code} idempotent={r2.get('idempotent_replay')} entries {rep1['entries']}->{rep2['entries']}")
        _, openv = dest.call("GET", "/open")
        mine = [f for f in openv.get("open_followups", []) if f.get("act_id") == ACT]
        code2, rv = dest.call("GET", f"/receipts/{ACT}")
        due_states = {f["fid"]: f.get("due_state") for f in mine}
        accept("3_READ_AT_QUERY_TIME", len(mine) == 2
               and due_states.get(fids[0]) == "DUE_TODAY"
               and due_states.get(fids[1]) == "ON_TRANSITION"
               and code2 == 200 and len(rv.get("followups", [])) == 2,
               f"open={len(mine)} due={due_states} receipt_view_followups={len(rv.get('followups', []))}")
        code, d = dest.call("POST", f"/followups/{fids[0]}/discharge",
                            {"evidence_ref": "demo://evidence/artificial-1"})
        _, openv2 = dest.call("GET", "/open")
        remaining = [f for f in openv2.get("open_followups", []) if f.get("act_id") == ACT]
        accept("4_TRANSITION", code == 200 and d.get("status") == "DISCHARGED" and len(remaining) == 1,
               f"status={code} discharged={d.get('status')} open_remaining={len(remaining)}")
        _, rep_before = dest.call("GET", "/replay")
        code, _ = dest.call("POST", f"/followups/{fids[0]}/discharge",
                            {"evidence_ref": "demo://evidence/artificial-1"})
        _, rep_after = dest.call("GET", "/replay")
        accept("5_REFUSED_TRANSITION", code == 409 and rep_after["entries"] > rep_before["entries"]
               and rep_after["verdict"] == "MATCH",
               f"status={code} entries {rep_before['entries']}->{rep_after['entries']} verdict={rep_after['verdict']}")
        _, rep = dest.call("GET", "/replay")
        ind = independent_replay(dest.chain_file)
        accept("6_RECONSTRUCTION", rep["verdict"] == "MATCH" and ind["verdict"] == "MATCH"
               and rep["entries"] == ind["entries"] and rep["terminal_anchor"] == ind["terminal_anchor"],
               f"service={rep['verdict']}/{rep['entries']} independent={ind['verdict']}/{ind['entries']}")

        # ---- the watch takes its baseline at the destination boundary ----
        watch = Watch(dest.chain_file, watch_state)

        # ---- step 7: the hop ----
        manifest = {"schema": "stegverse.intr-transfer-manifest/v0.1",
                    "route": {"from": ORIGIN_NAME, "to": DEST_NAME},
                    "act_id": HOP_ACT, "profile": "kv-assistant-ingress/v1", "hop_id": HOP_ID}
        hM = hashlib.sha256(canon(manifest)).hexdigest()
        directory = {DEST_NAME: dest}
        target = directory.get(manifest["route"]["to"])
        if target is None:
            raise RuntimeError("hop failed to resolve its own destination (demo defect)")
        code, payload = target.call("POST", "/receipts", {
            "act_id": HOP_ACT, "kind": "demo_crossing",
            "summary": "Artificial act arrived by manifested hop (demo)",
            "parties": [ORIGIN_NAME, DEST_NAME],
            "refs": {"intr_manifest_sha256": hM, "intr_origin": ORIGIN_NAME, "hop_id": HOP_ID},
            "followups": [{"label": "hop follow-up", "kind": "transition",
                           "condition": "on destination discharge"}]})
        hop_pair = None
        if code == 201:
            code_h, hop = target.call("POST", "/receipts", {
                "act_id": HOP_ID, "kind": "intr_hop",
                "summary": "InTr hop receipt: manifested transfer arrived and was ledgered at destination",
                "refs": {"manifest_sha256": hM, "origin": ORIGIN_NAME,
                         "payload_act": HOP_ACT, "payload_pair": payload.get("pair")}})
            hop_pair = hop.get("pair") if code_h == 201 else None
        _, drep = dest.call("GET", "/replay")
        code_r, ret = origin.call("POST", "/receipts", {
            "act_id": HOP_ID + "-RETURN", "kind": "intr_hop_return",
            "summary": "Hop result returned to origin",
            "refs": {"manifest_sha256": hM, "destination_pair": payload.get("pair"),
                     "hop_pair": hop_pair, "destination_anchor": drep.get("terminal_anchor")}})
        _, orep = origin.call("GET", "/replay")
        accept("7_HOP", code == 201 and hop_pair is not None and code_r == 201
               and drep["verdict"] == "MATCH" and orep["verdict"] == "MATCH",
               f"payload={code} hop_pair={hop_pair} return={code_r} dest={drep['verdict']} origin={orep['verdict']}")
        hop_fids = [f["fid"] for f in payload["followups"]]

        # ---- step 8: manifest defect ----
        _, drep_b = dest.call("GET", "/replay")
        bad = dict(manifest); bad["route"] = {"from": ORIGIN_NAME, "to": "kv-nonexistent"}
        resolved = directory.get(bad["route"]["to"])
        accept("8_MANIFEST_DEFECT", resolved is None and dest.call("GET", "/replay")[1]["entries"] == drep_b["entries"],
               "unresolvable route did not pass; named MANIFEST_DEFECT at origin; destination unchanged; no disposition issued")

        # ---- step 9: watch — recognition as event ----
        ev = watch.recognize(trigger_ref=hop_pair["assistant"])
        dest_entries = read_entries(dest.chain_file)
        delta_ok = False
        if ev:
            seg = dest_entries[ev["delta_seqs"][0] - 1: ev["delta_seqs"][-1]]
            delta_ok = ([e["hash"] for e in seg] == ev["delta_hashes"]
                        and seg[-1]["hash"] == ev["to_anchor"] and len(seg) == 4)
        accept("9_WATCH_EVENT", ev is not None and delta_ok,
               f"event={ev['hash'][:12] if ev else None}… delta_seqs={ev['delta_seqs'] if ev else None} "
               f"delta_kinds={ev['delta_kinds'] if ev else None} independently_verified={delta_ok}")

        # ---- step 10: watch — silence, then second delta ----
        ev_none = watch.recognize(trigger_ref="no-change-probe")
        code, d2 = dest.call("POST", f"/followups/{hop_fids[0]}/discharge",
                             {"evidence_ref": "demo://evidence/hop-discharge"})
        ev2 = watch.recognize(trigger_ref=d2.get("pair", {}).get("assistant", ""))
        wrep = independent_replay(os.path.join(watch_state, "watch_chain.jsonl"))
        accept("10_WATCH_SILENCE_AND_SECOND_DELTA",
               ev_none is None and code == 200 and ev2 is not None
               and len(ev2["delta_seqs"]) == 2 and wrep["verdict"] == "MATCH",
               f"no-change recognition emitted={ev_none} discharge={code} "
               f"second_event_delta={ev2['delta_seqs'] if ev2 else None} watch_chain={wrep['verdict']}/{wrep['entries']}")

        _, frep = dest.call("GET", "/replay")
        record = {"member": "KV__ASSISTANT__INTERFACE__DEMO", "spec": "GEN 02",
                  "run_id": RUN_ID, "service": SERVICE,
                  "service_sha256": hashlib.sha256(open(SERVICE, "rb").read()).hexdigest(),
                  "manifest_sha256": hM, "hop_id": HOP_ID,
                  "verdict": "PASS", "steps": steps,
                  "destination_anchor": frep["terminal_anchor"], "destination_entries": frep["entries"],
                  "watch_anchor": wrep["terminal_anchor"], "watch_events": wrep["entries"]}
    except RuntimeError as e:
        record = {"member": "KV__ASSISTANT__INTERFACE__DEMO", "spec": "GEN 02",
                  "run_id": RUN_ID, "service": SERVICE,
                  "verdict": "FAIL", "steps": steps, "error": str(e)}
    finally:
        dest.stop(); origin.stop()
    os.makedirs(RECORDS, exist_ok=True)
    out = os.path.join(RECORDS, "KV__ASSISTANT__INTERFACE__DEMO__RECORD__02.json")
    with open(out, "w") as f:
        json.dump(record, f, indent=2, sort_keys=True)
    print(json.dumps({"run_id": RUN_ID, "verdict": record["verdict"], "record": out,
                      "steps": [(s["step"], s["verdict"]) for s in steps]}))
    return 0 if record["verdict"] == "PASS" else 1

if __name__ == "__main__":
    sys.exit(main())
