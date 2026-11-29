"""Chain carry — capabilities carried in a provable chain surface.

Phase one of StegVerse Entity Economics, as an SDK capability. A
capability is not filed beside its proof; it is carried IN a chain:
its apparatus as content-addressed entries, its manifest as a pair,
its standing as the chain's replay. The surface is available through
any other chain: participating chains carry each other's anchors, so
from any one of them the carried capabilities can be located and
verified — no single chain is the only witness.

Two faces over one body, both full projections of the same state:
  - the machine face: the ledger itself, its replay, its anchors;
  - the human face: human_projection(), a readable statement of what
    is carried, what anchors are held, and what crossings stand.

A crossing of a carried capability binds its payment on the record:
the crossing pair names the rail receipt, or stands visibly UNBOUND —
an incomplete crossing, never a silent one. Completion binds to the
destination action, per the delivery-payment principle.

Carriage rule (the escrow refinement): the ecosystem's own apparatus
is public and is carried as content. A user's sensitive package is
never carried as content — its crossing rides this surface with the
chain holding hash, reference, and state only (not implemented here;
this module carries public apparatus).

The full KV package (the proof-surfaces tree) is the first carried
capability of record. StegOS takes shape around this carriage layer.

Built in the standing form — the transition grammar as data over the
ecosystem chain canon — because the ecosystem's new language is
demonstrated by the builds that stand, SV-011's forms first; it is
not a prerequisite conversion. Translation, when it comes, is proved
by replay equivalence, which this surface makes checkable.

Stdlib only.
"""
import base64, hashlib, json, os
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Chicago")


def _now():
    return datetime.now(TZ).isoformat(timespec="seconds")


def _load_chain_class():
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "kv_assistant", "chain.py")
    spec = importlib.util.spec_from_file_location("stegverse_carry_chain", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.Chain


class CarryError(Exception):
    """A carried capability cannot be reconstructed as manifested."""


def publish(chain_path, capability_id, apparatus, note=""):
    """Carry a capability in the chain: one content entry per apparatus
    file, then the manifest pair binding them by SHA-256."""
    Chain = _load_chain_class()
    chain = Chain(chain_path)
    for e in chain.entries:
        if e.get("kind") == "carry_manifest" and e.get("capability") == capability_id:
            raise FileExistsError(f"{capability_id} is already carried in this chain")
    files = {}
    for rel, data in sorted(apparatus.items()):
        h = hashlib.sha256(data).hexdigest()
        files[rel] = h
        chain.append({"kind": "carry_blob", "ts": _now(), "capability": capability_id,
                      "path": rel, "sha256": h,
                      "data_b64": base64.b64encode(data).decode()})
    base = {"kind": "carry_manifest", "ts": _now(), "capability": capability_id,
            "files": files, "note": note}
    a = chain.append({**base, "side": "carrier"})
    m = chain.append({**base, "side": "witness"})
    return {"capability": capability_id, "files": files,
            "manifest_pair": {"carrier": a["hash"], "witness": m["hash"]},
            "anchor": m["hash"]}


def carried(chain_path):
    Chain = _load_chain_class()
    out = {}
    for e in Chain(chain_path).entries:
        if e.get("kind") == "carry_manifest" and e.get("side") == "witness":
            out[e["capability"]] = e
    return out


def reconstruct(chain_path, capability_id):
    """Rebuild a carried capability's apparatus from the chain alone,
    verified against its manifest. Raises CarryError on any divergence."""
    Chain = _load_chain_class()
    chain = Chain(chain_path)
    mans = carried(chain_path)
    if capability_id not in mans:
        raise CarryError(f"{capability_id} is not carried in this chain")
    want = mans[capability_id]["files"]
    got = {}
    for e in chain.entries:
        if e.get("kind") == "carry_blob" and e.get("capability") == capability_id:
            data = base64.b64decode(e["data_b64"])
            if hashlib.sha256(data).hexdigest() != e["sha256"] or \
                    want.get(e["path"]) != e["sha256"]:
                raise CarryError(f"blob divergence at {e['path']}")
            got[e["path"]] = data
    if set(got) != set(want):
        raise CarryError(f"carried set diverges: missing {sorted(set(want) - set(got))}")
    return got


def carry_anchor(chain_path, other_chain_path, other_name):
    """Ledger another chain's anchor in this chain (a pair), so this
    surface carries the way to verify that one."""
    Chain = _load_chain_class()
    other = Chain(other_chain_path)
    rep = other.replay()
    base = {"kind": "anchor_carry", "ts": _now(), "chain": other_name,
            "anchor": rep["terminal_anchor"], "entries": rep["entries"],
            "verdict": rep["verdict"]}
    chain = Chain(chain_path)
    a = chain.append({**base, "side": "carrier"})
    m = chain.append({**base, "side": "witness"})
    return {"chain": other_name, "anchor": rep["terminal_anchor"],
            "pair": {"carrier": a["hash"], "witness": m["hash"]}}


def verify_through(carrier_chain_path, subject_chain_path, subject_name):
    """From the carrier chain's record alone, locate the subject's
    anchor and verify it against the subject's own replay. An anchor
    certifies a prefix of a growing chain, not its future: the subject
    is available through the carrier iff the carried anchor stands in
    the subject's history and the subject replays MATCH — the state at
    the carried anchor is verified, and newer state follows from it."""
    Chain = _load_chain_class()
    carried_anchor = None
    for e in Chain(carrier_chain_path).entries:
        if e.get("kind") == "anchor_carry" and e.get("chain") == subject_name \
                and e.get("side") == "witness":
            carried_anchor = e["anchor"]
    subject = Chain(subject_chain_path)
    rep = subject.replay()
    at = next((e["seq"] for e in subject.entries if e["hash"] == carried_anchor), None)
    ok = carried_anchor is not None and at is not None and rep["verdict"] == "MATCH"
    return {"available_through": ok, "carried_anchor": carried_anchor,
            "anchor_at_seq": at, "subject_anchor": rep["terminal_anchor"],
            "subject_replay": rep["verdict"]}


def record_crossing(chain_path, capability_id, origin, destination,
                    payment_receipt_ref=None):
    """A crossing of a carried capability, as a pair. The payment is
    bound by naming its rail receipt; without one the crossing stands
    UNBOUND — visible and incomplete, never silent."""
    Chain = _load_chain_class()
    chain = Chain(chain_path)
    base = {"kind": "carry_crossing", "ts": _now(), "capability": capability_id,
            "route": {"from": origin, "to": destination},
            "payment": {"state": "BOUND" if payment_receipt_ref else "UNBOUND",
                        "receipt_ref": payment_receipt_ref}}
    a = chain.append({**base, "side": "origin"})
    m = chain.append({**base, "side": "destination"})
    return {"route": base["route"], "payment": base["payment"],
            "pair": {"origin": a["hash"], "destination": m["hash"]}}


def human_projection(chain_path):
    """The human face: the same state, as a readable statement."""
    Chain = _load_chain_class()
    chain = Chain(chain_path)
    rep = chain.replay()
    lines = ["CARRIED CAPABILITIES — a provable chain surface",
             f"Chain replay: {rep['verdict']} · {rep['entries']} entries · "
             f"anchor {rep['terminal_anchor']}", ""]
    mans = carried(chain_path)
    if mans:
        lines.append("Carried here:")
        for cid, e in sorted(mans.items()):
            lines.append(f"  · {cid} — {len(e['files'])} files, "
                         f"hash-bound in the manifest pair")
    anchors = [e for e in chain.entries
               if e.get("kind") == "anchor_carry" and e.get("side") == "witness"]
    if anchors:
        lines.append("Anchors carried (verify those chains through this one):")
        for e in anchors:
            lines.append(f"  · {e['chain']} at {e['anchor']}")
    crossings = [e for e in chain.entries
                 if e.get("kind") == "carry_crossing" and e.get("side") == "destination"]
    if crossings:
        lines.append("Crossings:")
        for e in crossings:
            lines.append(f"  · {e['capability']}: {e['route']['from']} → "
                         f"{e['route']['to']} — payment {e['payment']['state']}")
    return "\n".join(lines) + "\n"


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(prog="stegverse-chain-carry")
    sub = p.add_subparsers(dest="cmd", required=True)
    pp = sub.add_parser("publish"); pp.add_argument("--chain", required=True)
    pp.add_argument("--capability", required=True); pp.add_argument("--apparatus", required=True)
    pr = sub.add_parser("reconstruct"); pr.add_argument("--chain", required=True)
    pr.add_argument("--capability", required=True); pr.add_argument("--out", required=True)
    pa = sub.add_parser("anchor"); pa.add_argument("--chain", required=True)
    pa.add_argument("--other", required=True); pa.add_argument("--name", required=True)
    pv = sub.add_parser("verify"); pv.add_argument("--through", required=True)
    pv.add_argument("--subject", required=True); pv.add_argument("--name", required=True)
    px = sub.add_parser("cross"); px.add_argument("--chain", required=True)
    px.add_argument("--capability", required=True); px.add_argument("--from", dest="origin", required=True)
    px.add_argument("--to", required=True); px.add_argument("--payment-ref")
    pj = sub.add_parser("project"); pj.add_argument("--chain", required=True)
    args = p.parse_args(argv)
    if args.cmd == "publish":
        apparatus = {}
        for r, _, files in os.walk(args.apparatus):
            for n in files:
                full = os.path.join(r, n)
                apparatus[os.path.relpath(full, args.apparatus)] = open(full, "rb").read()
        print(json.dumps(publish(args.chain, args.capability, apparatus), indent=2)); return 0
    if args.cmd == "reconstruct":
        for rel, data in reconstruct(args.chain, args.capability).items():
            dest = os.path.join(args.out, rel)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            open(dest, "wb").write(data)
        print(json.dumps({"reconstructed": args.capability, "into": args.out}, indent=2)); return 0
    if args.cmd == "anchor":
        print(json.dumps(carry_anchor(args.chain, args.other, args.name), indent=2)); return 0
    if args.cmd == "verify":
        print(json.dumps(verify_through(args.through, args.subject, args.name), indent=2)); return 0
    if args.cmd == "cross":
        print(json.dumps(record_crossing(args.chain, args.capability, args.origin,
                                         args.to, args.payment_ref), indent=2)); return 0
    print(human_projection(args.chain), end=""); return 0


if __name__ == "__main__":
    raise SystemExit(main())
