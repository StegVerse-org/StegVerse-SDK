#!/usr/bin/env python3
"""Membership battery driver.

Generates the membership instance from the table alone, runs the
battery against a working copy of the fixture org chain - two knocks
answered (one grant, one refusal of record), one knock left standing,
a role supersession, and a grant-then-revoke - derives the roster at
query time, and writes the segment outputs (the post-run org chain,
the refusal record for the gated attempts, the derived roster, the
generated instance) into the segment directory. Deterministic: the
same package files regenerate the same segment bytes. Standard library
only.
"""
import importlib.util, json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
OWNER = "Alice"

# (act, args) in battery order; gated refusals are recorded, not appended.
BATTERY = [
    ("knock",   ("Bob",)),
    ("admit",   (OWNER, "Bob", "member")),
    ("admit",   (OWNER, "Bob", "co_owner")),   # role supersession
    ("knock",   ("Carol",)),
    ("decline", (OWNER, "Carol")),
    ("knock",   ("Dave",)),                    # never determined
    ("knock",   ("Eve",)),
    ("admit",   (OWNER, "Eve", "member")),
    ("revoke",  (OWNER, "Eve")),
    ("admit",   (OWNER, "Zed", "member")),     # NO_KNOCK refusal
    ("admit",   ("Mallory", "Dave", "member")),  # NOT_OWNER refusal
]

def _load_instance(path):
    spec = importlib.util.spec_from_file_location("membership_instance", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def run(segment_dir):
    sys.path.insert(0, HERE)
    import check_table, generate_membership
    table_path = os.path.join(HERE, "membership_table_gen01.json")
    if not check_table.check(table_path):
        raise SystemExit("table NON_CONFORMANT; battery not run")
    work = tempfile.mkdtemp(prefix="membership-proof-")
    instance_path = os.path.join(work, "membership_instance.py")
    generate_membership.generate(table_path, instance_path)
    chain_path = os.path.join(work, "org_chain.jsonl")
    shutil.copy(os.path.join(HERE, "fixture", "org_chain.jsonl"), chain_path)
    mod = _load_instance(instance_path)
    inst = mod.MembershipInstance(chain_path)
    results, refusals = [], []
    for act, args in BATTERY:
        r = getattr(inst, act)(*args)
        results.append(r)
        if r["kind"] == "REFUSAL":
            refusals.append({"act": act, "args": list(args),
                             "failed_predicate": r["failed_predicate"],
                             "party": r["party"]})
    roster = inst.roster()
    os.makedirs(segment_dir, exist_ok=True)
    shutil.copy(chain_path, os.path.join(segment_dir, "org_chain.jsonl"))
    shutil.copy(instance_path, os.path.join(segment_dir, "membership_instance.py"))
    with open(os.path.join(segment_dir, "refusals.json"), "w") as f:
        json.dump(refusals, f, indent=1, ensure_ascii=False)
        f.write("\n")
    with open(os.path.join(segment_dir, "views.json"), "w") as f:
        json.dump(roster, f, indent=1, ensure_ascii=False)
        f.write("\n")
    shutil.rmtree(work)
    return {"results": results, "roster": roster}

if __name__ == "__main__":
    seg = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "segment")
    out = run(seg)
    members = [m for m, s in out["roster"].items() if s["member"]]
    print("battery complete ->", seg, "| members at close:", members)
