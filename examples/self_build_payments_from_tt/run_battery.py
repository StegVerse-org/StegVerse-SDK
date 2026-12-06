#!/usr/bin/env python3
"""Payments battery driver.

Generates the payments instance from the table alone, opens a fixture
KV chain (ShopKV), and runs thirteen acts against the table's gates:
two estimates, one contained purchase, a containment breach and a
no-estimate purchase (both refused, appending nothing), a payment, a
verify_membership attempted before settlement (refused), the
settlement, the binding that then stands, an allowance grant, and
three free-tier transfers (the middle one over the remaining
allowance, refused). Writes the segment outputs (the chain, the act
log with every refusal, the derived state snapshot, the generated
instance) into the segment directory. Deterministic. Standard
library only.
"""
import importlib.util, json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

def _load_instance(path):
    spec = importlib.util.spec_from_file_location("payments_instance", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def run(segment_dir):
    sys.path.insert(0, HERE)
    import check_table, generate_payments
    table_path = os.path.join(HERE, "payments_table_gen01.json")
    if not check_table.check(table_path):
        raise SystemExit("table NON_CONFORMANT; battery not run")
    work = tempfile.mkdtemp(prefix="payments-proof-")
    instance_path = os.path.join(work, "payments_instance.py")
    generate_payments.generate(table_path, instance_path)
    mod = _load_instance(instance_path)
    chain_path = os.path.join(work, "payments_chain.jsonl")
    inst = mod.PaymentsInstance.create(chain_path, "ShopKV", "company", "Alice")

    acts = []
    def act(name, fn, *args):
        outcome, detail = fn(*args)
        if outcome == "APPENDED":
            acts.append({"act": name, "outcome": "APPENDED",
                         "seq": detail["seq"]})
        else:
            acts.append({"act": name, "outcome": "REFUSED", "code": detail})
        return outcome, detail

    act("ESTIMATE P1 (est-1 for Bob, widget-pro license, 2500 uUSD)",
        inst.estimate, "P1", "est-1", "Bob", "widget-pro license", 2500, "uUSD")
    act("PURCHASE P1 (Bob, 2400, cites P1)",
        inst.purchase, "P1", "Bob", "ShopKV", 2400, "P1")
    act("ESTIMATE P2 (est-1 for Bob, support pack, 1000 uUSD)",
        inst.estimate, "P2", "est-1", "Bob", "support pack", 1000, "uUSD")
    act("PURCHASE P2 attempted (Bob, 1200, cites P2)",
        inst.purchase, "P2", "Bob", "ShopKV", 1200, "P2")
    act("PURCHASE P9 attempted (Bob, 500, cites NOPE)",
        inst.purchase, "P9", "Bob", "ShopKV", 500, "NOPE")
    act("PAYMENT FEE1 (Carol to ShopKV, 1500 uUSD, verify_membership fee)",
        inst.payment, "FEE1", "Carol", "ShopKV", 1500, "uUSD",
        "verify_membership", "Carol")
    act("VERIFY_BINDING attempted (ver-1, Carol, cites FEE1 before settlement)",
        inst.verify_binding, "ver-1", "Carol", "ShopKV", "FEE1")
    act("SETTLEMENT (settles FEE1, by rail-8374)",
        inst.settlement, "FEE1", "rail-8374")
    act("VERIFY_BINDING (ver-1, Carol, cites FEE1)",
        inst.verify_binding, "ver-1", "Carol", "ShopKV", "FEE1")
    act("ALLOWANCE_GRANT (Dave, 500, by Alice)",
        inst.allowance_grant, "Dave", 500, "Alice")
    act("TRANSFER free (Dave to ShopKV, 300)",
        inst.transfer_free, "Dave", "ShopKV", 300)
    act("TRANSFER free attempted (Dave to ShopKV, 250)",
        inst.transfer_free, "Dave", "ShopKV", 250)
    act("TRANSFER free (Dave to ShopKV, 200)",
        inst.transfer_free, "Dave", "ShopKV", 200)

    state = inst.state_snapshot()
    os.makedirs(segment_dir, exist_ok=True)
    shutil.copy(instance_path, os.path.join(segment_dir, "payments_instance.py"))
    shutil.copy(chain_path, os.path.join(segment_dir, "payments_chain.jsonl"))
    with open(os.path.join(segment_dir, "acts.json"), "w") as f:
        json.dump({"acts": acts}, f, indent=1, ensure_ascii=False)
        f.write("\n")
    with open(os.path.join(segment_dir, "state.json"), "w") as f:
        json.dump(state, f, indent=1, ensure_ascii=False)
        f.write("\n")
    shutil.rmtree(work)
    return {"acts": acts, "state": state}

if __name__ == "__main__":
    seg = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "segment")
    r = run(seg)
    appended = sum(1 for a in r["acts"] if a["outcome"] == "APPENDED")
    refused = sum(1 for a in r["acts"] if a["outcome"] == "REFUSED")
    print("battery complete ->", seg, "| acts:", len(r["acts"]),
          "| appended:", appended, "| refused:", refused)
