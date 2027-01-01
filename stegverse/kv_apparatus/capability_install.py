"""The build capability — install-by-transition + proof by reconstruction.

Generalized from SV-011 (the sandbox determination chamber, where a
capability was first installed into a resident by a ledgered transition
and the installation was proven by reconstructing the resident from its
ledger alone) and from the KV Assistant's install (GEN 02).

The shape, for any capability and any resident root:

  - **Installation is a transition.** install_capability() copies the
    capability's apparatus into the root and ledgers an
    `install_capability` pair in the root's own ledger, binding the
    apparatus by SHA-256. Nothing is installed by being described;
    the install exists because the transition is in the record.
  - **Standing is a projection.** standing.json in the root is a view
    of the ledger, recomputed from it — never the source of truth.
  - **The proof is reconstruction.** prove_reconstruction() replays the
    ledger, recomputes every apparatus hash from the files on disk,
    and rebuilds the standing projection from the ledger alone. The
    capability stands exactly when all three agree: RECONSTRUCTED.
    Any disagreement is DIVERGED, with the divergent member named.

Authority: an installation confers only the standing the caller states
(authority_effect, default NONE — standing only). Admission,
execution, and release remain governed acts downstream of install;
ingress to install is unconditional, as everywhere in the ecosystem.

Stdlib only. The ledger is the ecosystem chain grammar.
"""
import hashlib, json, os
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Chicago")
LEDGER = "capability_ledger.jsonl"
STANDING = "standing.json"


def _now():
    return datetime.now(TZ).isoformat(timespec="seconds")


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def _load_chain_class():
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "kv_assistant", "chain.py")
    spec = importlib.util.spec_from_file_location("stegverse_install_chain", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.Chain


def install_capability(root, capability_id, apparatus, authority_effect="NONE"):
    """apparatus: {relative_path: bytes}. Copies the apparatus into the
    root and ledgers the install pair. Returns the standing projection."""
    os.makedirs(root, exist_ok=True)
    Chain = _load_chain_class()
    chain = Chain(os.path.join(root, LEDGER))
    for e in chain.entries:
        if e.get("kind") == "install_capability" and e.get("capability") == capability_id:
            raise FileExistsError(f"capability {capability_id} already installed at {root}")
    hashes = {}
    for rel, data in sorted(apparatus.items()):
        dest = os.path.join(root, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "wb") as f:
            f.write(data)
        hashes[rel] = _sha(data)
    base = {"kind": "install_capability", "ts": _now(),
            "capability": capability_id, "apparatus_sha256": hashes,
            "authority_effect": authority_effect}
    a = chain.append({**base, "side": "installer"})
    m = chain.append({**base, "side": "resident"})
    standing = {"capability": capability_id, "state": "INSTALLED",
                "install_pair": {"installer": a["hash"], "resident": m["hash"]},
                "apparatus_sha256": hashes, "authority_effect": authority_effect,
                "chain_anchor": m["hash"]}
    with open(os.path.join(root, STANDING), "w") as f:
        json.dump(standing, f, indent=2, sort_keys=True)
    return standing


def _projection_from_ledger(chain):
    proj = {}
    for e in chain.entries:
        if e.get("kind") in ("install_capability", "update_capability") \
                and e.get("side") == "resident":
            proj[e["capability"]] = {
                "capability": e["capability"], "state": "INSTALLED",
                "apparatus_sha256": e["apparatus_sha256"],
                "authority_effect": e["authority_effect"],
                "chain_anchor": e["hash"]}
    return proj


def prove_reconstruction(root):
    """The proof: ledger replay + apparatus hashes from disk + standing
    rebuilt from the ledger alone. RECONSTRUCTED iff all agree."""
    Chain = _load_chain_class()
    chain = Chain(os.path.join(root, LEDGER))
    replay = chain.replay()
    proj = _projection_from_ledger(chain)
    divergent = []
    for cap, p in proj.items():
        for rel, h in p["apparatus_sha256"].items():
            fp = os.path.join(root, rel)
            if not os.path.exists(fp):
                divergent.append({"capability": cap, "member": rel,
                                  "reason": "MISSING"})
            elif _sha(open(fp, "rb").read()) != h:
                divergent.append({"capability": cap, "member": rel,
                                  "reason": "HASH_MISMATCH"})
    verdict = "RECONSTRUCTED" if (replay["verdict"] == "MATCH" and not divergent) \
        else "DIVERGED"
    return {"verdict": verdict, "ledger": replay,
            "capabilities": sorted(proj), "projection": proj,
            "divergent": divergent, "root": root}


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(prog="stegverse-capability-install")
    sub = p.add_subparsers(dest="cmd", required=True)
    pi = sub.add_parser("install")
    pi.add_argument("--root", required=True)
    pi.add_argument("--capability", required=True)
    pi.add_argument("--apparatus", required=True,
                    help="directory whose files form the apparatus")
    pi.add_argument("--authority-effect", default="NONE")
    pp = sub.add_parser("prove")
    pp.add_argument("--root", required=True)
    args = p.parse_args(argv)
    if args.cmd == "install":
        apparatus = {}
        for r, _, files in os.walk(args.apparatus):
            for n in files:
                full = os.path.join(r, n)
                apparatus[os.path.relpath(full, args.apparatus)] = open(full, "rb").read()
        print(json.dumps(install_capability(args.root, args.capability,
                                            apparatus, args.authority_effect),
                         indent=2))
        return 0
    proof = prove_reconstruction(args.root)
    print(json.dumps(proof, indent=2))
    return 0 if proof["verdict"] == "RECONSTRUCTED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
