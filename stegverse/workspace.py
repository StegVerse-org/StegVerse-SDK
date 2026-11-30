#!/usr/bin/env python3
"""The WorkSpace capability: necessity expression, and EOS
coordination when the expressed necessity stands.

The build rule (the principal, 2026-11-29): do not pre-build the
coordinator. A KV stands on its own with its resident Assistant.
The WorkSpace is the surface that holds a principal's KV
relationships together, and necessity expression is a WorkSpace
capability: when the state of the workspace's KVs shows a
coordination necessity (an act whose parties span more than one
KV), the Assistant expresses that necessity into the workspace
record as a transition. EOS coordination is born by that
expression, and only then.

When EOS stands, it creates receipts for its coordination and it
uses the Ecosystem and Build Lanes for the work itself. EOS is an
add-on fee, tiered like the public EOS: a fee per coordination
crossing, charged once for the crossing and apportioned across the
branches the work splits into, so the per-branch share falls as
the split widens. The branches' own work is metered in their own
records, never in EOS's. Fee values are data (the workspace
config); the mechanism is what is built here.

State is read at query time. Nothing polls. The WorkSpace grants
no authority by itself: every expression and every coordination
receipt stands on the KVs' own chains.
"""
import importlib.util, json, os
from datetime import datetime, timezone

_HERE = os.path.dirname(os.path.abspath(__file__))


def _load_chain():
    path = os.path.join(_HERE, "kv_assistant", "chain.py")
    spec = importlib.util.spec_from_file_location("ws_chain", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.Chain


Chain = _load_chain()


def _now():
    return datetime.now(timezone.utc).isoformat()


class NecessityNotExpressed(Exception):
    pass


def split_fee(fee_microusd, branches):
    """Apportion one crossing's fee across its branches: shares sum
    exactly to the fee, and each share falls as the split widens."""
    if branches < 1:
        raise ValueError("a crossing has at least one branch")
    base = fee_microusd // branches
    rem = fee_microusd - base * branches
    return [base + 1 if i < rem else base for i in range(branches)]


class WorkSpace:
    """state_dir holds config.json + workspace_chain.jsonl.
    config: {"eos_fee_tiers": {tier: fee_microusd_per_crossing}}"""

    def __init__(self, state_dir):
        self.dir = state_dir
        os.makedirs(state_dir, exist_ok=True)
        with open(os.path.join(state_dir, "config.json")) as f:
            self.config = json.load(f)
        self.chain = Chain(os.path.join(state_dir, "workspace_chain.jsonl"))
        self.kvs = {}  # kv_id -> resident object

    # ------------------------------------------------------------ KVs --
    def register_kv(self, kv_id, resident):
        self.kvs[kv_id] = resident

    # ------------------------------------------------------- necessity --
    def _coordination_requests(self):
        """Coordination requests standing in the workspace's KVs:
        acts whose parties span more than one registered KV."""
        out = {}
        for kv_id, resident in self.kvs.items():
            for e in resident.chain.entries:
                if e.get("side") != "assistant":
                    continue
                if e.get("act_kind") != "coordination_request":
                    continue
                parties = [p for p in (e.get("parties") or [])
                           if p in self.kvs]
                if len(set(parties)) >= 2:
                    out[e["act_id"]] = {"request_act_id": e["act_id"],
                                        "expressed_by": kv_id,
                                        "kvs": sorted(set(parties)),
                                        "evidence_hash": e["hash"]}
        return out

    def evaluate_necessity(self):
        """The uncovered necessities, read from state at query time.
        An empty list means no coordination is necessary."""
        covered = {e.get("request_act_id") for e in self.chain.entries
                   if e.get("kind") == "necessity_expressed"}
        return [r for rid, r in self._coordination_requests().items()
                if rid not in covered]

    def eos_standing(self):
        return any(e.get("kind") == "eos_born" for e in self.chain.entries)

    def express_necessity(self):
        """Ledger each uncovered necessity as a pair (assistant /
        workspace). The first expression births EOS coordination:
        an eos_born pair (workspace / eos). Returns the expressions,
        or None when no necessity stands (silence, like the watch)."""
        pending = self.evaluate_necessity()
        if not pending:
            return None
        expressed = []
        for req in pending:
            base = {"kind": "necessity_expressed", "ts": _now(),
                    "necessity": "cross_kv_coordination",
                    "request_act_id": req["request_act_id"],
                    "expressed_by": req["expressed_by"],
                    "kvs": req["kvs"], "evidence_hash": req["evidence_hash"],
                    "price_microusd": 0}
            self.chain.append({**base, "side": "assistant"})
            self.chain.append({**base, "side": "workspace"})
            expressed.append(req["request_act_id"])
            if not self.eos_standing():
                born = {"kind": "eos_born", "ts": _now(),
                        "born_by": req["request_act_id"],
                        "necessity": "cross_kv_coordination",
                        "price_microusd": 0}
                self.chain.append({**born, "side": "workspace"})
                self.chain.append({**born, "side": "eos"})
        return expressed

    # ----------------------------------------------------- coordination --
    def coordinate(self, act_id, branches, tier):
        """One EOS coordination crossing. branches: [{kv_id,
        work_amount_microusd}]. EOS ledgers a coordination receipt
        pair per branch (eos / branch) carrying that branch's share
        of the tier's crossing fee, apportioned by split_fee; the
        branch's own work is submitted to the branch's KV, metered
        in its own record at its own amount."""
        if not self.eos_standing():
            raise NecessityNotExpressed(
                "EOS does not stand: no necessity has been expressed")
        fee = int(self.config["eos_fee_tiers"][tier])
        shares = split_fee(fee, len(branches))
        out = {}
        for branch, share in zip(branches, shares):
            kv_id = branch["kv_id"]
            base = {"kind": "eos_coordination", "ts": _now(),
                    "act_id": act_id, "branch_kv": kv_id, "tier": tier,
                    "fee_total_microusd": fee, "branches": len(branches),
                    "fee_share_microusd": share, "price_microusd": share}
            self.chain.append({**base, "side": "eos"})
            self.chain.append({**base, "side": kv_id})
            self.kvs[kv_id].submit_act({
                "act_id": f"{act_id}:{kv_id}", "kind": "coordinated_work",
                "summary": f"branch of coordinated act {act_id}",
                "parties": [kv_id], "amount": branch["work_amount_microusd"],
                "refs": {"coordination": act_id}})
            out[kv_id] = share
        return out

    def replay(self):
        return self.chain.replay()


def main(argv=None):
    import sys
    argv = list(sys.argv[1:] if argv is None else argv)
    state = os.environ.get("WORKSPACE_STATE", "./workspace-state")
    ws = WorkSpace(state)
    cmd = argv[0] if argv else "status"
    if cmd == "status":
        print(json.dumps({"eos_standing": ws.eos_standing(),
                          "uncovered_necessities":
                              [r["request_act_id"]
                               for r in ws.evaluate_necessity()],
                          "entries": len(ws.chain.entries)}, indent=2))
    elif cmd == "replay":
        print(json.dumps(ws.replay(), indent=2))
    else:
        print("usage: stegverse-workspace [status|replay]")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
