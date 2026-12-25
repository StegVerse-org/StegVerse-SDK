#!/usr/bin/env python3
"""stegverse.api_key_bridge — the KV API Key bridge.

The simple model, as determined by the principal (2026-11-29):

- ALL tiers use KV API Keys, period. A KV's API keys are produced for
  that KV, are OWNED by the KV (not by the human owner, not by the
  platform), and are sealed in the SKAP Vault under that KV. StegVerse
  LLC API Keys are the same form at the ecosystem's own tier: property
  of the Ecosystem KV, used for all ecosystem uses.
- The bridge is the only enrolled SKAP component for these refs. It
  releases USE, never possession: a call crosses the bridge, the bridge
  releases the KV's provider key from the vault for that act, forwards
  the call, and the raw key never crosses to the client side.
- Every call is metered: token counts from the provider's response,
  priced at that provider's API rates (data, entered per provider —
  the pricing input is the providers' published API pricing, not a
  tier schedule), plus the external-function fee. The metering is
  written as a receipt pair in the bridge's own chain AND as a receipt
  inside the KV itself (through the KV Assistant resident), so the
  KV's own record carries its usage and its cost.
- Spend is governed before it happens: a per-KV window cap is
  evaluated against the call's maximum authorization before the
  provider is called. Past the cap the call is refused, the refusal
  is receipted on both sides, and zero calls are made (the
  ME-PRESPEND-01 grammar).
- Tiers (principal, 2026-11-29): the KV AI Assistant tiers are five,
  roughly similar to the current LLM tiers and the developer tier,
  and to the ecosystem's other five-tier products. In the metered
  form the tiers govern LIMITS, never capability and never the unit
  price: each tier (data, in config) carries a spend-window cap and
  a key capacity; K3 is the developer tier, whose primary form is
  programmatic bridge access. The ecosystem token price and the
  margin are the same at every tier.
- Pricing (principal, 2026-11-29): every receipt pair is priced.
  There is ONE ecosystem token price: the current market rates for
  tokens, weight-averaged (the weights are the ecosystem's own
  metered usage), used as the StegVerse ecosystem and Build Lane
  token price. A call's price is its tokens at that price plus a
  margin — the margin is the cost of the services being provided,
  and the aim is that all services are handled by the StegVerse
  Ecosystem and Build Lanes as this grows. The ecosystem price is
  itself ledgered as a pair whenever it moves, so the price stands
  by the record. Refusals and denials carry a price of zero, stated.

State: a directory holding config.json (vault URL, the bridge's
component token, provider profiles + rates, window caps, resident
roots), keys.json (bridge-key hashes only), and bridge_chain.jsonl.
The provider keys themselves exist ONLY inside the SKAP Vault.
"""
import hashlib, importlib.util, json, os, secrets, sys, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_chain_mod = _load_module("kv_assistant_chain_for_bridge",
                          os.path.join(HERE, "kv_assistant", "chain.py"))
Chain = _chain_mod.Chain


def _sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def _http_json(url, obj=None, headers=None, timeout=120):
    data = json.dumps(obj).encode() if obj is not None else None
    req = urllib.request.Request(url, data=data, method="POST" if data else "GET")
    req.add_header("Content-Type", "application/json")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError:
        raise  # the destination answered; the caller maps its status
    except OSError as e:  # URLError and timeouts: no usable answer to the one bounded request
        from stegverse.destination_refusal import destination_unavailable
        e.disposition = destination_unavailable(
            url, e, "the caller's manifest-bound transition; a request that was sent may have been "
                    "acted on, so check its effect at the destination before sending it again")
        raise


def compute_token_price(providers, weights=None):
    """The ecosystem token price: the market rates for tokens,
    weight-averaged into one value (microUSD per 1M tokens, in/out
    blended). Weights default to equal; the bridge passes its own
    metered usage per provider, so the price is derived from the
    record of what the ecosystem actually runs."""
    weights = weights or {}
    num = den = 0
    for pid, prof in providers.items():
        w = weights.get(pid, 1)
        blended = (int(prof["rate_in_microusd_per_1m"])
                   + int(prof["rate_out_microusd_per_1m"])) // 2
        num += w * blended
        den += w
    return num // den if den else 0


class BridgeError(Exception):
    def __init__(self, code, detail=None):
        super().__init__(code)
        self.code = code
        self.detail = detail or {}


class ApiKeyBridge:
    def __init__(self, state_dir):
        self.dir = state_dir
        with open(os.path.join(state_dir, "config.json")) as f:
            self.cfg = json.load(f)
        self.chain = Chain(os.path.join(state_dir, "bridge_chain.jsonl"))
        self.keys_path = os.path.join(state_dir, "keys.json")
        self.keys = json.load(open(self.keys_path)) if os.path.exists(self.keys_path) else {}

    # ------------------------------------------------------------ util --
    def _save_keys(self):
        with open(self.keys_path, "w") as f:
            json.dump(self.keys, f, indent=1, sort_keys=True)

    def _pair(self, kind, payload):
        a = self.chain.append({**payload, "kind": kind, "side": "bridge"})
        b = self.chain.append({**payload, "kind": kind, "side": "kv"})
        return a, b

    def _resident(self, kv_id):
        root = self.cfg.get("kv_residents", {}).get(kv_id)
        if not root:
            return None
        mod = _load_module("kv_assistant_resident_for_bridge",
                           os.path.join(HERE, "kv_assistant", "resident.py"))
        return mod.KVAssistantResident(root)

    def _kv_receipt(self, kv_id, act):
        res = self._resident(kv_id)
        if res is not None:
            return res.submit_act(act)
        return None

    def margin(self, provider_id=None):
        if "margin_microusd_per_act" in self.cfg:
            return int(self.cfg["margin_microusd_per_act"])
        if provider_id and provider_id in self.cfg["providers"]:
            return int(self.cfg["providers"][provider_id]
                       .get("fee_microusd_per_call", 0))
        return 0

    def token_price(self):
        weights = {}
        for e in self.chain.entries:
            if e.get("kind") == "api_call" and e.get("side") == "bridge":
                pid = e.get("provider_id")
                weights[pid] = weights.get(pid, 0) + int(e.get("tokens_in", 0)) \
                    + int(e.get("tokens_out", 0))
        return compute_token_price(self.cfg["providers"], weights), weights

    def ensure_price_ledgered(self):
        price, weights = self.token_price()
        last = None
        for e in self.chain.entries:
            if e.get("kind") == "token_price":
                last = e.get("price_microusd_per_1m")
        if last != price:
            self._pair("token_price",
                       {"price_microusd_per_1m": price,
                        "weights_basis": "metered usage per provider "
                                         "(equal weights before any usage)",
                        "price_microusd": 0})
        return price

    def usage_total(self, kv_id):
        total = 0
        for e in self.chain.entries:
            if e.get("kind") == "api_call" and e.get("side") == "bridge" \
                    and e.get("kv_id") == kv_id:
                total += e.get("cost_microusd", 0)
        return total

    # ---------------------------------------------------------- tiers --
    def tier_of(self, kv_id):
        return self.cfg.get("kv_tiers", {}).get(kv_id)

    def window_cap(self, kv_id):
        if kv_id in self.cfg.get("windows", {}):
            return self.cfg["windows"][kv_id]
        tier = self.tier_of(kv_id)
        tdef = self.cfg.get("tiers", {}).get(tier or "", {})
        return tdef.get("window_microusd")

    def key_limit(self, kv_id):
        tier = self.tier_of(kv_id)
        tdef = self.cfg.get("tiers", {}).get(tier or "", {})
        return tdef.get("max_keys")

    # -------------------------------------------------- key production --
    def produce_key(self, kv_id, provider_id, provider_key_value, vault_entry_code):
        """Produce a KV API Key: the provider key is deposited into the
        SKAP Vault under this KV (owned by the KV), and the KV receives
        a bridge key — the credential it presents. The provider key
        never leaves the vault except to this bridge, per act."""
        if provider_id not in self.cfg["providers"]:
            raise BridgeError("PROVIDER_UNKNOWN", {"provider_id": provider_id})
        limit = self.key_limit(kv_id)
        held = sum(1 for k in self.keys.values() if k["kv_id"] == kv_id)
        if limit is not None and held >= limit:
            self._pair("api_key_refused",
                       {"kv_id": kv_id, "provider_id": provider_id,
                        "failure_code": "TIER_KEY_LIMIT",
                        "tier": self.tier_of(kv_id), "max_keys": limit,
                        "price_microusd": 0})
            raise BridgeError("TIER_KEY_LIMIT",
                              {"tier": self.tier_of(kv_id), "max_keys": limit})
        label = provider_id + "-api-key"
        try:
            _, dep = _http_json(self.cfg["vault_url"] + "/deposit",
                                {"entry_code": vault_entry_code,
                                 "value": provider_key_value,
                                 "binding": "@" + kv_id, "label": label})
        except urllib.error.HTTPError as e:
            raise BridgeError("VAULT_DEPOSIT_REFUSED", {"status": e.code})
        if dep.get("disposition") != "ALLOW":
            raise BridgeError("VAULT_DEPOSIT_REFUSED", dep)
        ref = dep["credential_ref"]
        self.ensure_price_ledgered()
        bridge_key = "kvbr_" + secrets.token_urlsafe(32)
        kh = _sha(bridge_key)
        self.keys[kh] = {"kv_id": kv_id, "provider_id": provider_id,
                         "skap_ref": ref, "owner": kv_id}
        self._save_keys()
        a, b = self._pair("key_produced",
                          {"kv_id": kv_id, "provider_id": provider_id,
                           "skap_ref": ref, "owner": kv_id,
                           "bridge_key_sha256": kh,
                           "provider_key_sha256": dep["value_sha256"],
                           "price_microusd": self.margin(provider_id)})
        self._kv_receipt(kv_id, {
            "act_id": "KEY-" + kh[:16], "kind": "api_key_produced",
            "summary": f"KV API Key produced for provider {provider_id}; "
                       "the key is owned by this KV and sealed in the SKAP Vault",
            "parties": [kv_id, "stegverse.api_key_bridge"],
            "amount": self.margin(provider_id),
            "refs": {"skap_ref": ref, "bridge_pair": [a["hash"], b["hash"]]}})
        return {"bridge_key": bridge_key, "skap_ref": ref,
                "owner": kv_id, "provider_id": provider_id}

    # ------------------------------------------------------------ call --
    def call(self, bridge_key, payload):
        kh = _sha(bridge_key or "")
        rec = self.keys.get(kh)
        if rec is None:
            self._pair("api_call_refused",
                       {"failure_code": "BRIDGE_KEY_UNKNOWN",
                        "bridge_key_sha256": kh, "price_microusd": 0})
            raise BridgeError("BRIDGE_KEY_UNKNOWN")
        kv_id, provider_id, ref = rec["kv_id"], rec["provider_id"], rec["skap_ref"]
        prof = self.cfg["providers"][provider_id]
        cap = self.window_cap(kv_id)
        price = self.ensure_price_ledgered()
        margin = self.margin(provider_id)
        # pre-spend: maximum authorization for this call, at the
        # ecosystem token price plus the margin
        prompt_est = max(1, sum(len(json.dumps(m)) for m in
                                payload.get("messages", [])) // 4)
        max_out = int(payload.get("max_tokens", 1024))
        auth = (prompt_est + max_out) * price // 1000000 + margin
        spent = self.usage_total(kv_id)
        if cap is not None and spent + auth > cap:
            a, b = self._pair("api_call_denied",
                              {"kv_id": kv_id, "provider_id": provider_id,
                               "failure_code": "WINDOW_CAP_EXCEEDED",
                               "window_spent_microusd": spent,
                               "window_cap_microusd": cap,
                               "authorization_microusd": auth,
                               "price_microusd": 0})
            self._kv_receipt(kv_id, {
                "act_id": "DENY-" + a["hash"][:16], "kind": "api_usage_denied",
                "summary": "API call refused before spend: window cap exceeded",
                "parties": [kv_id, "stegverse.api_key_bridge"], "amount": 0,
                "refs": {"failure_code": "WINDOW_CAP_EXCEEDED",
                         "bridge_pair": [a["hash"], b["hash"]]}})
            raise BridgeError("WINDOW_CAP_EXCEEDED",
                              {"window_spent_microusd": spent,
                               "window_cap_microusd": cap})
        # release of use: the KV's key, from the vault, for this act only
        try:
            _, rel = _http_json(self.cfg["vault_url"] + "/release",
                                {"credential_ref": ref},
                                headers={"X-Component-Token":
                                         self.cfg["component_token"]})
        except urllib.error.HTTPError as e:
            body = {}
            try:
                body = json.loads(e.read().decode())
            except Exception:
                pass
            self._pair("api_call_refused",
                       {"kv_id": kv_id, "provider_id": provider_id,
                        "failure_code": "VAULT_RELEASE_REFUSED",
                        "detail": body.get("failure_code"),
                        "price_microusd": 0})
            raise BridgeError("VAULT_RELEASE_REFUSED",
                              {"status": e.code, "detail": body})
        if rel.get("disposition") != "ALLOW":
            raise BridgeError("VAULT_RELEASE_REFUSED", rel)
        provider_key = rel["value"]
        # the call itself — the raw key goes to the provider, nowhere else
        try:
            _, resp = _http_json(prof["base_url"] + "/v1/chat/completions",
                                 payload,
                                 headers={"Authorization": "Bearer " + provider_key})
        except urllib.error.HTTPError as e:
            raise BridgeError("PROVIDER_ERROR", {"status": e.code})
        usage = resp.get("usage", {})
        tin = int(usage.get("prompt_tokens", prompt_est))
        tout = int(usage.get("completion_tokens", 0))
        cost = (tin + tout) * price // 1000000 + margin
        call_id = "CALL-" + secrets.token_hex(8)
        a, b = self._pair("api_call",
                          {"kv_id": kv_id, "provider_id": provider_id,
                           "call_id": call_id, "tokens_in": tin,
                           "tokens_out": tout, "cost_microusd": cost,
                           "price_microusd": cost,
                           "token_price_microusd_per_1m": price,
                           "margin_microusd": margin,
                           "rate_basis": "the ecosystem token price: market "
                                         "rates weight-averaged by metered "
                                         "usage, plus the margin"})
        self._kv_receipt(kv_id, {
            "act_id": call_id, "kind": "api_usage",
            "summary": f"Metered API call via {provider_id}: "
                       f"{tin} in / {tout} out, {cost} microUSD",
            "parties": [kv_id, "stegverse.api_key_bridge"],
            "amount": cost,
            "refs": {"bridge_pair": [a["hash"], b["hash"]],
                     "tokens_in": tin, "tokens_out": tout}})
        resp["_bridge"] = {"call_id": call_id, "cost_microusd": cost,
                            "tokens_in": tin, "tokens_out": tout,
                            "receipt_pair": [a["hash"], b["hash"]]}
        return resp

    def replay(self):
        return self.chain.replay()


def serve(state_dir, port):
    bridge = ApiKeyBridge(state_dir)

    class H(BaseHTTPRequestHandler):
        def _json(self, code, obj):
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/health":
                return self._json(200, {"status": "ok",
                                        "service": "api-key-bridge"})
            if self.path == "/replay":
                return self._json(200, bridge.replay())
            if self.path.startswith("/usage/"):
                kv = self.path.split("/", 2)[2]
                return self._json(200, {"kv_id": kv,
                                        "metered_microusd": bridge.usage_total(kv)})
            return self._json(404, {"error": "not found"})

        def do_POST(self):
            try:
                body = json.loads(self.rfile.read(
                    int(self.headers.get("Content-Length", 0))).decode())
            except Exception:
                return self._json(422, {"error": "bad json"})
            try:
                if self.path == "/keys":
                    out = bridge.produce_key(body["kv_id"], body["provider_id"],
                                             body["provider_key"],
                                             body["vault_entry_code"])
                    return self._json(201, out)
                if self.path == "/v1/chat/completions":
                    auth = self.headers.get("Authorization", "")
                    key = auth[7:] if auth.startswith("Bearer ") else ""
                    return self._json(200, bridge.call(key, body))
            except BridgeError as e:
                code = {"BRIDGE_KEY_UNKNOWN": 403,
                        "WINDOW_CAP_EXCEEDED": 402,
                        "VAULT_RELEASE_REFUSED": 409}.get(e.code, 422)
                return self._json(code, {"error": e.code, **e.detail})
            except KeyError as e:
                return self._json(422, {"error": "missing field " + str(e)})
            return self._json(404, {"error": "not found"})

        def log_message(self, *a):
            pass

    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "serve":
        state = os.environ.get("BRIDGE_STATE", argv[1] if len(argv) > 1 else ".")
        port = int(os.environ.get("BRIDGE_PORT", "8850"))
        serve(state, port)
        return 0
    print("usage: stegverse-api-bridge serve <state_dir> "
          "(env BRIDGE_STATE, BRIDGE_PORT)")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
