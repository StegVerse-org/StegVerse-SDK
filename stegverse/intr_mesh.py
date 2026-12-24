"""The InTr mesh — destinations and manifested hops, as an SDK capability.

The mesh is the layer above residents. A **destination** is a declared,
addressable endpoint (a standing resident's surface) under a profile. A
**manifest** states a route between destinations. A **hop** is the
manifested transfer itself: it either passes — the destination ledgers
the payload act and a hop receipt, and returns the result — or it does
not pass, resolving to exactly one of:

  - ManifestDefect: the manifest is wrong (no such destination, the
    route does not resolve, the carried act does not match). Named at
    the origin, before or at the destination's refusal; no disposition
    is issued by the transfer, and nothing is ledgered anywhere.
  - HopFailure: the route resolved but the transfer itself failed
    (endpoint unreachable, surface error, or the returned anchor does
    not verify against the destination's own replay).

On a pass, the origin ledgers the return as a pair in its own ledger,
bound to the manifest hash, the destination's hop pair, and the
destination's chain anchor — which this module verifies against the
destination's /replay before ledgering. The hop's proof is the pair of
records: the destination's hop receipt and the origin's return, each
replayable in its own ledger.

The destination registry is state, readable at query time: a JSON file
of declared destinations. Registering a destination is a local act of
declaration; it confers no standing on the destination itself.

Relation to the rest of the SDK: the resident-side hop lives in
stegverse.kv_assistant (receive_hop / send_hop over the same manifest
schema); the organization-scale lane over GitHub-carried ledgers is
stegverse.intr_destination_hop_lane, whose production binding stands
gated on its own record (no production inter-org hop receipt has been
ledgered; the TV/TVC credential path is a pending owner decision).
This module claims the mesh grammar and its execution between standing
resident endpoints — not a production inter-org crossing.

Stdlib only.
"""
import hashlib, json, os
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Chicago")
MANIFEST_SCHEMA = "stegverse.intr-transfer-manifest/v0.1"


def _now():
    return datetime.now(TZ).isoformat(timespec="seconds")


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode()


class ManifestDefect(Exception):
    """The manifested transfer does not pass: the manifest is wrong."""


class HopFailure(Exception):
    """The manifested transfer does not pass: the hop itself failed.

    ``.disposition`` is the six-field record when the destination gave no usable answer."""

    def __init__(self, message, disposition=None):
        super().__init__(message)
        self.disposition = disposition


# ------------------------------------------------------------- registry --
def load_registry(path):
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return {"schema": "stegverse.intr-mesh-registry/v0.1", "destinations": {}}


def register_destination(path, dest_id, endpoint, profile="kv-assistant-ingress/v1"):
    reg = load_registry(path)
    reg["destinations"][dest_id] = {"endpoint": endpoint.rstrip("/"),
                                    "profile": profile, "declared_at": _now()}
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(reg, f, indent=2, sort_keys=True)
    os.replace(tmp, path)
    return reg["destinations"][dest_id]


def resolve(reg, dest_id):
    dest = reg.get("destinations", {}).get(dest_id)
    if not dest:
        raise ManifestDefect(f"destination {dest_id!r} is not declared in the mesh registry")
    return dest


# ----------------------------------------------------------------- hop --
def compose_manifest(origin_id, dest_id, act_id, hop_id):
    return {"schema": MANIFEST_SCHEMA,
            "route": {"from": origin_id, "to": dest_id},
            "act_id": act_id, "profile": "kv-assistant-ingress/v1",
            "hop_id": hop_id}


def _load_chain_class():
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "kv_assistant", "chain.py")
    spec = importlib.util.spec_from_file_location("stegverse_mesh_chain", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.Chain


def _unanswered(destination, error, retry_entrypoint, failure_code="DESTINATION_DID_NOT_ANSWER"):
    from stegverse.destination_refusal import destination_unavailable
    return destination_unavailable(destination, error, retry_entrypoint, failure_code)


def execute_hop(registry_path, origin_id, origin_chain_path, dest_id, act,
                hop_id=None, timeout=15):
    """Execute one manifested hop from the origin to a declared
    destination and ledger the return (a pair) in the origin's ledger.
    Returns the hop result. Raises ManifestDefect / HopFailure."""
    import secrets, urllib.request, urllib.error
    reg = load_registry(registry_path)
    dest = resolve(reg, dest_id)  # ManifestDefect before any traffic
    hop_id = hop_id or ("HOP-" + secrets.token_hex(4).upper())
    manifest = compose_manifest(origin_id, dest_id, act.get("act_id"), hop_id)
    body = json.dumps({"manifest": manifest, "act": act}).encode()
    req = urllib.request.Request(dest["endpoint"] + "/hop", data=body,
                                 method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            result = json.loads(r.read())
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")
        if e.code == 422:
            raise ManifestDefect(detail)
        raise HopFailure(f"destination surface answered HTTP {e.code}: {detail}")
    except Exception as e:
        raise HopFailure(f"transfer to {dest['endpoint']} failed: {e}",
                         _unanswered(dest["endpoint"] + "/hop", e, f"execute_hop to {dest_id}: read the "
                                     f"destination's /replay for {hop_id} first; the act may have landed"))
    # verify the destination anchor against the destination's own replay
    try:
        with urllib.request.urlopen(dest["endpoint"] + "/replay",
                                    timeout=timeout) as r:
            replay = json.loads(r.read())
    except Exception as e:
        raise HopFailure(f"destination replay unreadable after hop: {e}",
                         _unanswered(dest["endpoint"] + "/replay", e, f"GET {dest['endpoint']}/replay for "
                                     f"{hop_id}; the hop was accepted, so do not send the act again",
                                     "DESTINATION_REPLAY_UNREADABLE_AFTER_HOP"))
    if replay.get("verdict") != "MATCH" or \
            replay.get("terminal_anchor") != result.get("destination_anchor"):
        raise HopFailure("destination anchor does not verify against its replay")
    Chain = _load_chain_class()
    chain = Chain(origin_chain_path)
    base = {"kind": "intr_hop_return", "ts": _now(),
            "act_id": hop_id + "-RETURN",
            "summary": "Mesh hop return: manifested transfer passed and verified",
            "refs": {"manifest_sha256": hashlib.sha256(canon(manifest)).hexdigest(),
                     "destination": dest_id,
                     "destination_pair": result["payload"].get("pair"),
                     "hop_pair": result["hop_pair"],
                     "destination_anchor": result["destination_anchor"]}}
    a = chain.append({**base, "side": "origin"})
    m = chain.append({**base, "side": "mesh"})
    return {"manifest": manifest, "result": result,
            "return_pair": {"origin": a["hash"], "mesh": m["hash"]},
            "origin_chain": chain.replay()}


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(prog="stegverse-intr-mesh")
    sub = p.add_subparsers(dest="cmd", required=True)
    pr = sub.add_parser("register")
    pr.add_argument("--registry", required=True)
    pr.add_argument("--id", required=True)
    pr.add_argument("--endpoint", required=True)
    pr.add_argument("--profile", default="kv-assistant-ingress/v1")
    pl = sub.add_parser("list")
    pl.add_argument("--registry", required=True)
    ph = sub.add_parser("hop")
    ph.add_argument("--registry", required=True)
    ph.add_argument("--origin", required=True)
    ph.add_argument("--origin-chain", required=True)
    ph.add_argument("--to", required=True)
    ph.add_argument("--act", required=True, help="path to the act JSON")
    args = p.parse_args(argv)
    if args.cmd == "register":
        print(json.dumps(register_destination(args.registry, args.id,
                                              args.endpoint, args.profile), indent=2))
        return 0
    if args.cmd == "list":
        print(json.dumps(load_registry(args.registry), indent=2))
        return 0
    with open(args.act) as f:
        act = json.load(f)
    try:
        out = execute_hop(args.registry, args.origin, args.origin_chain,
                          args.to, act)
    except ManifestDefect as e:
        print(json.dumps({"outcome": "MANIFEST_DEFECT", "detail": str(e)}, indent=2))
        return 2
    except HopFailure as e:
        print(json.dumps({"outcome": "HOP_FAILURE", "detail": str(e)}, indent=2))
        return 3
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
