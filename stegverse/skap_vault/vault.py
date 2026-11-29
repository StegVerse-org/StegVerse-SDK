#!/usr/bin/env python3
"""SKAP Vault -- placement surface + governed release route (fleet service).

The standard placement door for any KV user's SKAP Vault. Custody is
undifferentiated (one sealed store); governance is in the record: every
deposit pair is written under one KV identity, bound at deposit by the
depositor's statement (@<entity>), and the chain carries hashes,
references and states only -- never a value.

Principal acts (deposit, revoke, records) each consume a fresh single-use
entry code: the identity act is fresh at the moment of the act, and the
code determines which KV the act lands in. A value entered under one KV's
code cannot be read, listed or revoked under another's.

Component acts (release) present a component token; the value leaves only
in the release response body, held by the caller in memory for its act.
Release after revocation is FAIL_CLOSED with zero bytes out.

State: SKAPV_STATE dir -- master.key (0600), sealed.json (ciphertext only),
entry_codes.json (hashes only), component_tokens.json (hashes only),
vault_chain.jsonl (the receipt chain).
"""
import base64, hashlib, hmac, json, os, secrets, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chain import Chain

STATE = os.environ.get("SKAPV_STATE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "state"))
PORT = int(os.environ.get("SKAPV_PORT", "8812"))
IDLE = int(os.environ.get("SKAPV_IDLE_EXIT_SECONDS", "120"))
GOAL = "SKAP-PLACEMENT-AND-RELEASE-001"
os.makedirs(STATE, exist_ok=True)
CHAIN = Chain(os.path.join(STATE, "vault_chain.jsonl"))
LOCK = threading.Lock()
LAST = [time.time()]

def _load(name, default):
    p = os.path.join(STATE, name)
    if os.path.exists(p):
        with open(p) as f: return json.load(f)
    return default

def _save(name, obj):
    p = os.path.join(STATE, name)
    tmp = p + ".tmp"
    with open(tmp, "w") as f: json.dump(obj, f, indent=1, sort_keys=True)
    os.replace(tmp, p)

def master_key():
    p = os.path.join(STATE, "master.key")
    if os.path.exists(p):
        with open(p, "rb") as f: return f.read()
    k = secrets.token_bytes(32)
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as f: f.write(k)
    return k

KEY = master_key()

def _stream(key, nonce, n):
    out = b""
    i = 0
    while len(out) < n:
        out += hmac.new(key, nonce + i.to_bytes(4, "big"), hashlib.sha256).digest()
        i += 1
    return out[:n]

def seal(value: str):
    vb = value.encode("utf-8")
    nonce = secrets.token_bytes(16)
    ct = bytes(a ^ b for a, b in zip(vb, _stream(KEY, nonce, len(vb))))
    tag = hmac.new(KEY, b"tag" + nonce + ct, hashlib.sha256).hexdigest()
    return {"nonce": base64.b64encode(nonce).decode(), "ct": base64.b64encode(ct).decode(),
            "tag": tag, "value_sha256": hashlib.sha256(vb).hexdigest()}

def unseal(rec):
    nonce = base64.b64decode(rec["nonce"]); ct = base64.b64decode(rec["ct"])
    tag = hmac.new(KEY, b"tag" + nonce + ct, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(tag, rec["tag"]): return None
    vb = bytes(a ^ b for a, b in zip(ct, _stream(KEY, nonce, len(ct))))
    if hashlib.sha256(vb).hexdigest() != rec["value_sha256"]: return None
    return vb.decode("utf-8")

def six(code, predicate, repair, retry="POST the corrected act", next_attempt="caller correction"):
    return {"disposition": "NON-ALLOW", "failure_code": code, "failed_predicate": predicate,
            "required_evidence_or_repair": repair, "retry_entrypoint": retry,
            "owning_goal": GOAL, "next_attempt": next_attempt}

def check_entry_code(code):
    """Consume a fresh entry code; return kv_id or a six-field refusal."""
    if not code or not isinstance(code, str):
        return None, six("ENTRY_CODE_MISSING", "a placement act carries a fresh entry code",
                         "present the single-use entry code issued for your KV")
    h = hashlib.sha256(code.encode()).hexdigest()
    codes = _load("entry_codes.json", {})
    rec = codes.get(h)
    if not rec:
        return None, six("ENTRY_CODE_UNKNOWN", "the entry code is on record", "use an issued entry code")
    if rec.get("used"):
        return None, six("ENTRY_CODE_SPENT", "the entry code is unused (single-use, fresh per act)",
                         "issue a fresh entry code for this act")
    if time.time() > rec.get("expires", 0):
        return None, six("ENTRY_CODE_EXPIRED", "the entry code is within its validity window",
                         "issue a fresh entry code for this act")
    rec["used"] = True; rec["used_at"] = int(time.time())
    codes[h] = rec; _save("entry_codes.json", codes)
    return rec["kv_id"], None

def pair_id():
    return "PAIR-" + secrets.token_hex(4).upper()

PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>SKAP Vault -- Place a credential</title>
<style>body{font-family:system-ui;max-width:34rem;margin:2rem auto;padding:0 1rem}label{display:block;margin-top:1rem;font-weight:600}
input{width:100%;padding:.55rem;margin-top:.3rem;box-sizing:border-box}button{margin-top:1.2rem;padding:.6rem 1.2rem}
.note{color:#555;font-size:.9rem}#out{white-space:pre-wrap;word-break:break-all;margin-top:1rem}</style></head>
<body><h1>SKAP Vault</h1>
<p class="note">Place a credential into your vault. Your entry code says which KV this
deposit belongs to. On submit, the value seals into the vault and you receive the
receipt pair and a credential reference. The value is never stored anywhere else,
never shown again, and releases only through the governed route.</p>
<form id="f">
<label>Entry code<input id="entry_code" autocomplete="off" required></label>
<label>Credential value<input id="value" type="password" autocomplete="off" required></label>
<label>Bound to (destination, as @entity)<input id="binding" placeholder="@receipt-mailer" required></label>
<label>Label<input id="label" placeholder="smtp-mailbox" required></label>
<button type="submit">Seal into the vault</button></form>
<div id="out"></div>
<script src="/app.js"></script></body></html>"""

APP_JS = """document.getElementById('f').addEventListener('submit', async (e) => {
  e.preventDefault();
  const body = {entry_code: entry_code.value, value: value.value, binding: binding.value, label: label.value};
  const r = await fetch('/deposit', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
  const j = await r.json();
  document.getElementById('out').textContent = JSON.stringify(j, null, 2);
  if (j.credential_ref) document.getElementById('value').value = '';
});"""

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _json(self, code, obj):
        b = json.dumps(obj, indent=1, sort_keys=True).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        try: return json.loads(self.rfile.read(n) or b"{}")
        except Exception: return {}
    def do_GET(self):
        LAST[0] = time.time()
        if self.path == "/health":
            self._json(200, {"status": "ok", "service": "skap-vault",
                             "chain": CHAIN.replay()["verdict"]})
        elif self.path == "/":
            b = PAGE.encode()
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        elif self.path == "/app.js":
            b = APP_JS.encode()
            self.send_response(200); self.send_header("Content-Type", "text/javascript")
            self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        elif self.path == "/replay":
            self._json(200, CHAIN.replay())
        else:
            self._json(404, six("NOT_FOUND", "the path exists", "use /, /deposit, /release, /revoke, /records, /replay"))
    def do_POST(self):
        LAST[0] = time.time()
        body = self._body()
        if self.path == "/deposit": return self._deposit(body)
        if self.path == "/release": return self._release(body)
        if self.path == "/revoke": return self._revoke(body)
        if self.path == "/records": return self._records(body)
        self._json(404, six("NOT_FOUND", "the path exists", "use /, /deposit, /release, /revoke, /records, /replay"))
    def _deposit(self, body):
        with LOCK:
            kv_id, err = check_entry_code(body.get("entry_code"))
            if err: return self._json(403, err)
            value, binding, label = body.get("value"), body.get("binding"), body.get("label")
            if not value or not isinstance(value, str):
                return self._json(422, six("VALUE_MISSING", "a deposit carries a value", "enter the credential value"))
            if not binding or not binding.startswith("@"):
                return self._json(422, six("BINDING_FORM", "the destination binding is stated as @<entity>",
                                           "state the destination as @<entity-name>, per the depositor's statement"))
            if not label or not all(c.isalnum() or c in "-_" for c in label):
                return self._json(422, six("LABEL_FORM", "the label is a simple reference slug",
                                           "use letters, digits, '-' or '_'"))
            ref = f"SKAP://{kv_id}/{label}"
            sealed = _load("sealed.json", {})
            if ref in sealed:
                return self._json(409, six("REF_EXISTS", "the credential_ref is unclaimed in this KV",
                                           "choose a new label, or revoke the existing credential first"))
            rec = seal(value); rec.update({"kv_id": kv_id, "binding": binding, "label": label, "state": "SEALED"})
            sealed[ref] = rec; _save("sealed.json", sealed)
            pid = pair_id()
            base = {"pair_id": pid, "credential_ref": ref, "kv_id": kv_id, "binding": binding,
                    "value_sha256": rec["value_sha256"]}
            d = CHAIN.append({**base, "kind": "deposit", "side": "vault"})
            s = CHAIN.append({**base, "kind": "seal", "side": "member", "state": "SEALED"})
            self._json(200, {"disposition": "ALLOW", "credential_ref": ref, "kv_id": kv_id,
                             "binding": binding, "value_sha256": rec["value_sha256"],
                             "deposit_pair": {"deposit_hash": d["hash"], "seal_hash": s["hash"]},
                             "chain_verdict": CHAIN.replay()["verdict"]})
    def _release(self, body):
        with LOCK:
            tok = self.headers.get("X-Component-Token") or ""
            tokens = _load("component_tokens.json", {})
            th = hashlib.sha256(tok.encode()).hexdigest()
            if not tok or th not in tokens:
                return self._json(403, six("COMPONENT_TOKEN", "the releasing component is enrolled",
                                           "present an enrolled component token"))
            ref = body.get("credential_ref")
            sealed = _load("sealed.json", {})
            rec = sealed.get(ref)
            if not rec:
                return self._json(404, six("REF_UNKNOWN", "the credential_ref is on record", "release a deposited credential_ref"))
            if rec["state"] == "REVOKED":
                pid = pair_id()
                CHAIN.append({"pair_id": pid, "kind": "release", "side": "vault",
                              "credential_ref": ref, "kv_id": rec["kv_id"], "disposition": "FAIL_CLOSED",
                              "failure_code": "RELEASE_AFTER_REVOKE"})
                return self._json(409, six("RELEASE_AFTER_REVOKE",
                                           "a revoked credential releases zero bytes, by construction",
                                           "the revocation stands; deposit a new credential if the service is to resume",
                                           next_attempt="no retry -- revocation is final for this ref"))
            value = unseal(rec)
            if value is None:
                return self._json(500, six("SEAL_INTEGRITY", "the sealed record verifies against its tag and hash",
                                           "custody repair by the vault operator", next_attempt="custody repair"))
            pid = pair_id()
            base = {"pair_id": pid, "credential_ref": ref, "kv_id": rec["kv_id"],
                    "component": tokens[th], "value_sha256": rec["value_sha256"]}
            CHAIN.append({**base, "kind": "release", "side": "vault"})
            CHAIN.append({**base, "kind": "release", "side": "component"})
            self._json(200, {"disposition": "ALLOW", "credential_ref": ref, "value": value})
    def _revoke(self, body):
        with LOCK:
            kv_id, err = check_entry_code(body.get("entry_code"))
            if err: return self._json(403, err)
            ref = body.get("credential_ref")
            sealed = _load("sealed.json", {})
            rec = sealed.get(ref)
            if not rec:
                return self._json(404, six("REF_UNKNOWN", "the credential_ref is on record", "revoke a deposited credential_ref"))
            if rec["kv_id"] != kv_id:
                return self._json(403, six("CROSS_KV_ACT", "an act lands only in the KV its entry code belongs to",
                                           "use an entry code issued for the KV that holds this credential"))
            if rec["state"] == "REVOKED":
                return self._json(409, six("ALREADY_REVOKED", "the credential is not already revoked", "the revocation already stands"))
            rec["state"] = "REVOKED"; sealed[ref] = rec; _save("sealed.json", sealed)
            pid = pair_id()
            base = {"pair_id": pid, "credential_ref": ref, "kv_id": kv_id, "value_sha256": rec["value_sha256"]}
            CHAIN.append({**base, "kind": "revoke", "side": "vault"})
            CHAIN.append({**base, "kind": "revoke", "side": "member"})
            self._json(200, {"disposition": "ALLOW", "credential_ref": ref, "state": "REVOKED",
                             "chain_verdict": CHAIN.replay()["verdict"]})
    def _records(self, body):
        with LOCK:
            kv_id, err = check_entry_code(body.get("entry_code"))
            if err: return self._json(403, err)
            sealed = _load("sealed.json", {})
            out = [{"credential_ref": ref, "binding": r["binding"], "label": r["label"],
                    "value_sha256": r["value_sha256"], "state": r["state"]}
                   for ref, r in sorted(sealed.items()) if r["kv_id"] == kv_id]
            self._json(200, {"kv_id": kv_id, "records": out})

def issue_code(kv_id, ttl=900):
    code = secrets.token_hex(12)
    codes = _load("entry_codes.json", {})
    codes[hashlib.sha256(code.encode()).hexdigest()] = {"kv_id": kv_id, "expires": int(time.time()) + ttl, "used": False}
    _save("entry_codes.json", codes)
    return code

def enroll_component(name):
    tok = secrets.token_hex(16)
    tokens = _load("component_tokens.json", {})
    tokens[hashlib.sha256(tok.encode()).hexdigest()] = name
    _save("component_tokens.json", tokens)
    return tok

def idle_watch():
    while True:
        time.sleep(5)
        if time.time() - LAST[0] > IDLE: os._exit(0)

def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--issue":
        print(issue_code(sys.argv[2])); return
    if len(sys.argv) > 2 and sys.argv[1] == "--enroll":
        print(enroll_component(sys.argv[2])); return
    threading.Thread(target=idle_watch, daemon=True).start()
    if os.environ.get("LISTEN_FDS"):
        import socket
        s = socket.socket(fileno=3); s.setblocking(True)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), H, bind_and_activate=False)
        srv.socket = s
        srv.server_address = s.getsockname()
        srv.serve_forever()
    else:
        ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()

if __name__ == "__main__":
    main()
