#!/usr/bin/env python3
"""Payments replay: the verification of the payments segment.

Recomputes everything the segment claims, from the packaged files
alone: the table's conformance, the chain's replay, containment
re-derived for every purchase (its cited estimate earlier, unconsumed
before it, its amount containing the purchase), the estimate
standings (P1 consumed by its purchase; P2 still standing, because a
refused act consumes nothing), the settled binding pair (the binding
cites a settlement that settles the member's payment, and the member
derives BOUND), the unsettled leg binding nothing (the pre-settlement
attempt refused in the act log; exactly one binding entry on the
chain), the free-tier allowance as a pure derivation (Dave: 500
granted, 300 and 200 transferred, 0 remaining; no balance stored
anywhere on the chain), the refusals appending nothing (the chain
holds exactly the appended acts, in order), a tamper case (the
purchase amount raised and every hash recomputed: the hash chain
verifies and the containment audit still flags the breach, because
replay checks the rules, not only the hashes), the filed segment's
consistency with a fresh instance over the filed chain, and a full
regeneration of the battery requiring byte-identical outputs.
Prints PAYMENTS REPLAY: MATCH on success. Standard library only.
"""
import hashlib, importlib.util, json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SEG = os.path.join(HERE, "segment")

def canon(o):
    return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)

def entry_hash(seq, prev, payload):
    return hashlib.sha256(canon({"seq": seq, "prev": prev, "payload": payload}).encode()).hexdigest()

def load(path):
    return [json.loads(l) for l in open(path) if l.strip()]

def verify(entries):
    prev = "GENESIS"
    for i, e in enumerate(entries, 1):
        if e["seq"] != i or e["prev"] != prev or e["hash"] != entry_hash(e["seq"], e["prev"], e["payload"]):
            return False
        prev = e["hash"]
    return True

RESULTS = []
def check(name, good):
    RESULTS.append(bool(good))
    print(("PASS" if good else "FAIL"), name)
    return good

def main():
    sys.path.insert(0, HERE)
    import check_table

    check("table conformant, digest recomputes",
          check_table.check(os.path.join(HERE, "payments_table_gen01.json")))

    chain_path = os.path.join(SEG, "payments_chain.jsonl")
    entries = load(chain_path)
    check("segment chain replays (hash chain, KV_GENESIS first)",
          verify(entries)
          and entries[0]["payload"].get("kind") == "KV_GENESIS")

    spec = importlib.util.spec_from_file_location(
        "payments_instance_seg", os.path.join(SEG, "payments_instance.py"))
    inst_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inst_mod)
    inst = inst_mod.PaymentsInstance(chain_path)
    acts = json.load(open(os.path.join(SEG, "acts.json")))["acts"]
    state = json.load(open(os.path.join(SEG, "state.json")))

    check("containment re-derived: the one purchase on the chain is within its cited estimate",
          inst.containment_audit() == [("P1", True)])

    check("estimate standings derive: P1 CONSUMED by purchase P1; P2 STANDING (the refused breach consumed nothing)",
          inst.estimate_state("P1") == ("CONSUMED", "P1")
          and inst.estimate_state("P2") == ("STANDING", None))

    binds = [e for e in entries if e["payload"].get("kind") == "VERIFY_BINDING"]
    stls = {e["hash"]: e for e in entries if e["payload"].get("kind") == "SETTLEMENT"}
    pays = {e["hash"]: e for e in entries if e["payload"].get("kind") == "PAYMENT"}
    pair_ok = (len(binds) == 1
               and binds[0]["payload"]["cites_settlement"] in stls
               and stls[binds[0]["payload"]["cites_settlement"]]["payload"]["cites"]
                   == binds[0]["payload"]["cites_payment"]
               and pays[binds[0]["payload"]["cites_payment"]]["payload"]["for_member"] == "Carol")
    check("the settled binding pair stands: the binding cites a settlement that settles Carol's payment; Carol derives BOUND",
          pair_ok and inst.binding_standing("Carol") == ("BOUND", binds[0]["payload"]["cites_settlement"]))

    refused = [a for a in acts if a["outcome"] == "REFUSED"]
    check("unsettled binds nothing: the pre-settlement verify attempt is REFUSED PAYMENT_NOT_SETTLED in the act log, and exactly one VERIFY_BINDING entry exists on the chain",
          any(a["code"] == "PAYMENT_NOT_SETTLED" for a in refused) and len(binds) == 1)

    check("free-tier allowance derives: Dave remaining 0 (500 granted - 300 - 200), and no payload on the chain stores a balance",
          inst.allowance_remaining("Dave") == 0
          and all("balance" not in e["payload"] for e in entries))

    appended = [a for a in acts if a["outcome"] == "APPENDED"]
    check("refusals appended nothing: the chain holds exactly the appended acts in order (10 entries incl. genesis), and the four refusals carry their codes",
          len(entries) == 10
          and [a["seq"] for a in appended] == list(range(2, 11))
          and [a["code"] for a in refused] == ["CONTAINMENT_BREACH", "NO_ESTIMATE",
                                               "PAYMENT_NOT_SETTLED", "ALLOWANCE_EXCEEDED"])

    # tamper: raise the purchase amount and recompute every hash; the
    # hash chain verifies, the containment audit must still flag it
    tmp = tempfile.mkdtemp(prefix="payments-tamper-")
    tpath = os.path.join(tmp, "chain.jsonl")
    forged = []
    prev = "GENESIS"
    for i, e in enumerate(entries, 1):
        p = dict(e["payload"])
        if p.get("kind") == "PURCHASE":
            p["amount"] = 2600
        forged.append({"seq": i, "prev": prev, "payload": p,
                       "hash": entry_hash(i, prev, p)})
        prev = forged[-1]["hash"]
    with open(tpath, "w") as f:
        for e in forged:
            f.write(canon(e) + "\n")
    forged_inst = inst_mod.PaymentsInstance(tpath)
    tamper_ok = (verify(forged)
                 and forged_inst.containment_audit() == [("P1", False)])
    shutil.rmtree(tmp)
    check("tamper: amount raised to 2600 with all hashes recomputed - hash chain verifies, containment audit flags the breach",
          tamper_ok)

    check("the filed segment is consistent: a fresh instance over the filed chain derives the filed state snapshot",
          inst.state_snapshot() == state)

    import run_battery
    tmp = tempfile.mkdtemp(prefix="payments-regen-")
    run_battery.run(tmp)
    ok = all(open(os.path.join(SEG, fn), "rb").read()
             == open(os.path.join(tmp, fn), "rb").read()
             for fn in ("payments_chain.jsonl", "acts.json", "state.json",
                        "payments_instance.py"))
    shutil.rmtree(tmp)
    check("battery regenerates byte-identical segment outputs", ok)

    print("PAYMENTS REPLAY:", "MATCH" if all(RESULTS) else "NON_MATCH",
          f"({sum(RESULTS)}/{len(RESULTS)})")
    return 0 if all(RESULTS) else 1

if __name__ == "__main__":
    sys.exit(main())
