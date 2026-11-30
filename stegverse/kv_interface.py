#!/usr/bin/env python3
"""kv_interface - the member surface of a KnowledgeVault.

The interface is the surface a member actually opens, and it has two
acts:

ENTRY - one card. A member presents a handle and a KV class; the act
stands their KV up as a transition (the Assistant resident installed
into its own root, ledgered), registers it in the member's WorkSpace,
and returns the KV's standing. Re-entry with the same handle returns
the same KV: entry is idempotent, never a second installation.

ASK - the EOS answer surface over the member's own KV. A question is
answered from the KV's own record and from nowhere else: the Assistant
facilitates the query, the answer cites the receipt it came from, and
the query itself is ledgered in the member's KV as a priced pair -
the developed margin per priced act when the record answers, zero
when it does not (a refusal-class pair, priced as the grammar states).
An answer the record does not support is never invented: the surface
says the record does not hold it, and prices the pair at zero.

EOS itself is not pre-built here. A single-KV question is answered by
the Assistant directly and births nothing. A question whose parties
span more than one of the member's KVs is a coordination necessity:
the interface submits it as a coordination request, the WorkSpace
expresses the necessity (the Assistant's expression, the WorkSpace's
capability, per the build rule of 2026-11-29), EOS is born by that
expression, and the coordination is receipted per branch with the
crossing fee split across the branches. EOS fee values are data,
entered against the public EOS tiers; this module reads them from its
config and invents none.

State-transition shape throughout: no polling, no standing EOS, no
answer without a receipt behind it.
"""
import hashlib
import importlib.util
import json
import os
import re
from datetime import datetime, timezone

_HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(_HERE, rel))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_resident_mod = _load("kv_interface_resident",
                      os.path.join("kv_assistant", "resident.py"))
_workspace_mod = _load("kv_interface_workspace", "workspace.py")
Chain = _workspace_mod.Chain
KVAssistantResident = _resident_mod.KVAssistantResident
WorkSpace = _workspace_mod.WorkSpace

DEFAULT_MARGIN_MICROUSD = 50000  # the developed margin per priced act


def _now():
    return datetime.now(timezone.utc).isoformat()


def _kv_id_for(handle, kv_class):
    slug = re.sub(r"[^A-Za-z0-9]+", "-", handle.strip()).strip("-").upper()
    return f"{kv_class}-{slug}" if slug else f"{kv_class}-MEMBER"


class MemberInterface:
    """base_dir holds: interface_chain.jsonl, workspace/ (the member's
    WorkSpace state), members/<kv_id>/ (each KV's resident root)."""

    def __init__(self, base_dir, margin_microusd=DEFAULT_MARGIN_MICROUSD,
                 eos_fee_tiers=None):
        self.base = base_dir
        os.makedirs(base_dir, exist_ok=True)
        self.chain = Chain(os.path.join(base_dir, "interface_chain.jsonl"))
        self.margin = int(margin_microusd)
        ws_dir = os.path.join(base_dir, "workspace")
        os.makedirs(ws_dir, exist_ok=True)
        cfg_path = os.path.join(ws_dir, "config.json")
        if not os.path.exists(cfg_path):
            with open(cfg_path, "w") as f:
                json.dump({"eos_fee_tiers": eos_fee_tiers or {}}, f)
        self.workspace = WorkSpace(ws_dir)
        self.residents = {}
        members = os.path.join(base_dir, "members")
        if os.path.isdir(members):
            for kv_id in sorted(os.listdir(members)):
                root = os.path.join(members, kv_id)
                if os.path.exists(os.path.join(root, "resident.json")):
                    self._attach(kv_id, root)

    # ------------------------------------------------------------ entry --
    def _attach(self, kv_id, root):
        resident = KVAssistantResident(root)
        self.residents[kv_id] = resident
        self.workspace.register_kv(kv_id, resident)
        return resident

    def enter(self, handle, kv_class="MyKV"):
        """The one-card act. Stands the member's KV up as a transition
        on first entry; returns the same KV on every re-entry."""
        kv_id = _kv_id_for(handle, kv_class)
        root = os.path.join(self.base, "members", kv_id)
        if kv_id in self.residents:
            return {"kv_id": kv_id, "kv_class": kv_class,
                    "reentry": True, "standing": self.standing(kv_id)}
        resident = KVAssistantResident.install(root, kv_id=kv_id)
        self._attach(kv_id, root)
        base = {"kind": "entry", "ts": _now(), "kv_id": kv_id,
                "kv_class": kv_class, "handle_hash":
                hashlib.sha256(handle.encode()).hexdigest(),
                "price_microusd": 0}
        self.chain.append({**base, "side": "interface"})
        self.chain.append({**base, "side": "member"})
        return {"kv_id": kv_id, "kv_class": kv_class, "reentry": False,
                "standing": self.standing(kv_id)}

    @staticmethod
    def _verdict(chain_view):
        return chain_view.get("verdict") if isinstance(chain_view, dict) \
            else chain_view

    def standing(self, kv_id):
        resident = self.residents[kv_id]
        view = resident.state_view()
        return {"kv_id": kv_id, "receipts": view["receipts"],
                "followups_open": view["followups_open"],
                "chain": self._verdict(view["chain"]),
                "as_of": view["as_of"]}

    # --------------------------------------------------------- member act --
    def record(self, kv_id, act):
        """A member's own act in their own KV, receipted as a pair."""
        return self.residents[kv_id].submit_act(act)

    # -------------------------------------------------------------- ask --
    _STOPWORDS = {"the", "what", "did", "does", "about", "with", "for",
                  "and", "was", "were", "are", "has", "have", "had",
                  "that", "this", "from", "into", "your", "yours"}

    @staticmethod
    def _searchable(entry):
        parts = [entry.get("summary") or "", entry.get("act_kind") or "",
                 entry.get("act_id") or "",
                 json.dumps(entry.get("refs") or {})]
        return " ".join(parts).lower()

    def _find(self, resident, question):
        tokens = {t for t in re.findall(r"[a-z0-9]+", question.lower())
                  if len(t) >= 3 and t not in self._STOPWORDS}
        if not tokens:
            return None
        need = min(2, len(tokens))
        best, best_score = None, 0
        for e in resident.chain.entries:
            if e.get("side") != "assistant" or e.get("kind") != "receipt":
                continue
            text = self._searchable(e)
            score = sum(1 for t in tokens if t in text)
            if score > best_score:
                best, best_score = e, score
        return best if best_score >= need else None

    def ask(self, kv_id, question, act_id):
        """EOS over one member KV. Answered from the KV's own record,
        cited to its receipt, priced in the KV; absence is stated and
        priced zero. Births no EOS: no coordination is necessary."""
        resident = self.residents[kv_id]
        hit = self._find(resident, question)
        if hit is None:
            self.record(kv_id, {
                "act_id": act_id, "kind": "eos_query",
                "summary": f"EOS query, not in the record: {question}",
                "parties": [kv_id], "amount": 0,
                "refs": {"result": "not_in_record", "facilitator": "assistant",
                         "answered_from": "own_record"}})
            return {"kv_id": kv_id, "answered": False,
                    "answer": "Your record does not hold that.",
                    "price_microusd": 0, "eos_born": False}
        answer = (f"From your record: {hit.get('summary')} "
                  f"[act {hit['act_id']}, receipt {hit['hash'][:16]}...]")
        self.record(kv_id, {
            "act_id": act_id, "kind": "eos_query",
            "summary": f"EOS query answered from the record: {question}",
            "parties": [kv_id], "amount": self.margin,
            "refs": {"result": "answered", "facilitator": "assistant",
                     "answered_from": "own_record",
                     "source_act": hit["act_id"], "source_hash": hit["hash"]}})
        return {"kv_id": kv_id, "answered": True, "answer": answer,
                "source_act": hit["act_id"], "source_hash": hit["hash"],
                "price_microusd": self.margin, "eos_born": False}

    def ask_across(self, kv_ids, question, act_id, tier,
                   work_amount_microusd=0):
        """A question spanning more than one of the member's KVs. The
        coordination request is submitted; the WorkSpace expresses the
        necessity if it stands; EOS is born by the expression; the
        coordination is receipted per branch, fee split across them."""
        first = kv_ids[0]
        self.record(first, {
            "act_id": act_id + ":request", "kind": "coordination_request",
            "summary": f"Coordination requested: {question}",
            "parties": list(kv_ids), "amount": 0,
            "refs": {"question": question}})
        expressed = self.workspace.express_necessity()
        if not expressed:
            return {"answered": False, "eos_born": False,
                    "reason": "no_necessity_stood"}
        branches = [{"kv_id": k, "work_amount_microusd": work_amount_microusd}
                    for k in kv_ids]
        shares = self.workspace.coordinate(act_id, branches, tier)
        return {"answered": True, "eos_born": self.workspace.eos_standing(),
                "expressed": expressed, "fee_shares_microusd": shares}

    def replay(self):
        return {"interface": self._verdict(self.chain.replay()),
                "workspace": self._verdict(self.workspace.replay()),
                "kvs": {k: self._verdict(r.state_view()["chain"])
                        for k, r in self.residents.items()}}


# ------------------------------------------------------------- surface --
_CARD = """<!DOCTYPE html><html><head><meta charset='utf-8'>
<meta name='viewport' content='width=device-width,initial-scale=1'>
<title>MyKV - enter your KnowledgeVault</title>
<style>body{font-family:Georgia,serif;max-width:640px;margin:40px auto;
padding:0 16px;color:#1a1a1a}h1{font-size:26px}label{display:block;
margin:14px 0 4px}input,select,textarea{width:100%;padding:10px;
font-size:16px;box-sizing:border-box}button{margin-top:16px;padding:12px;
width:100%;font-size:16px;background:#111;color:#fff;border:0}
#out{white-space:pre-wrap;margin-top:20px;font-size:15px;line-height:1.5}
</style></head><body>
<h1>MyKV</h1>
<p>One card. Your handle and your kind of Vault, and your KV stands:
your record, your receipts, your Assistant, answering from your
record and nowhere else.</p>
<label>Your handle</label>
<input id='handle' autocomplete='off'>
<label>Kind of Vault</label>
<select id='class'><option>MyKV</option><option>OrgKV</option>
<option>CompanyKV</option><option>GovKV</option><option>EDUKV</option>
</select>
<button onclick='enter()'>Enter my KV</button>
<div id='askbox' style='display:none'>
<label>Ask EOS, over your own record</label>
<textarea id='q' rows='3'></textarea>
<button onclick='ask()'>Ask</button>
</div>
<div id='out'></div>
<script>
let KV=null, N=0;
async function post(p, obj){const r=await fetch(p,{method:'POST',
headers:{'Content-Type':'application/json'},body:JSON.stringify(obj)});
return r.json()}
async function enter(){const h=document.getElementById('handle').value;
const c=document.getElementById('class').value;
const r=await post('/enter',{handle:h,kv_class:c}); KV=r.kv_id;
document.getElementById('out').textContent=
(r.reentry?'Welcome back. ':'Your KV stands. ')+'KV: '+r.kv_id+
' - receipts: '+r.standing.receipts+', chain: '+r.standing.chain;
document.getElementById('askbox').style.display='block'}
async function ask(){const q=document.getElementById('q').value; N++;
const r=await post('/ask',{kv_id:KV,question:q,act_id:'Q-'+Date.now()+'-'+N});
document.getElementById('out').textContent=r.answer+
(r.answered?'':'')+'\\n(price: '+r.price_microusd+' microUSD)'}
</script></body></html>"""


def serve(base_dir, port=8825, margin_microusd=DEFAULT_MARGIN_MICROUSD,
          eos_fee_tiers=None):
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    iface = MemberInterface(base_dir, margin_microusd, eos_fee_tiers)

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code, body, ctype="application/json"):
            data = body if isinstance(body, bytes) else body.encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path in ("/", "/enter"):
                self._send(200, _CARD, "text/html; charset=utf-8")
            elif self.path == "/health":
                self._send(200, json.dumps(
                    {"status": "ok", "service": "kv-interface",
                     "kvs": sorted(iface.residents)}))
            else:
                self._send(404, json.dumps({"error": "not found"}))

        def do_POST(self):
            try:
                obj = json.loads(self.rfile.read(
                    int(self.headers.get("Content-Length") or 0)))
            except Exception:
                self._send(400, json.dumps({"error": "bad json"}))
                return
            try:
                if self.path == "/enter":
                    out = iface.enter(obj["handle"],
                                      obj.get("kv_class", "MyKV"))
                elif self.path == "/ask":
                    out = iface.ask(obj["kv_id"], obj["question"],
                                    obj["act_id"])
                else:
                    self._send(404, json.dumps({"error": "not found"}))
                    return
                self._send(200, json.dumps(out))
            except Exception as e:
                self._send(400, json.dumps({"error": str(e)}))

        def log_message(self, *a):
            pass

    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(prog="stegverse-kv-interface")
    ap.add_argument("cmd", choices=["serve"])
    ap.add_argument("--base", required=True)
    ap.add_argument("--port", type=int, default=8825)
    a = ap.parse_args(argv)
    if a.cmd == "serve":
        serve(a.base, a.port)


if __name__ == "__main__":
    main()
