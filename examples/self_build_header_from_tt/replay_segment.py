#!/usr/bin/env python3
"""Header replay: the verification of the header segment.

Recomputes everything the segment claims, from the packaged files
alone: the table's conformance, every faced chain, the holder's rows
(exactly the affiliations in force, class and role per row), the named
exclusions, the role in force following the selection across renders,
holder-relativity (a second holder's different header over the same
records), the view-act property (faced files byte-identical across
renders, re-checked live), derivation freshness (a superseding grant
on a scratch copy changes the next render with no header-side state),
and a full regeneration of the battery requiring byte-identical
outputs. Prints HEADER REPLAY: MATCH on success. Standard library
only.
"""
import hashlib, importlib.util, json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SEG = os.path.join(HERE, "segment")
FIX = os.path.join(HERE, "fixture")
FACED = ["bob_kv.jsonl", "family_kv.jsonl", "company_kv.jsonl",
         "stranger_kv.jsonl", "revoked_kv.jsonl"]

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
          check_table.check(os.path.join(HERE, "header_table_gen01.json")))

    chains = {name: load(os.path.join(FIX, name)) for name in FACED}
    check("all five faced chains replay",
          all(verify(c) for c in chains.values()))

    spec = importlib.util.spec_from_file_location(
        "header_instance_seg", os.path.join(SEG, "header_instance.py"))
    inst_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inst_mod)
    inst = inst_mod.HeaderInstance(
        [(name, os.path.join(FIX, name)) for name in FACED])
    renders = [inst.render(h, s) for h, s in
               (("Bob", "FamilyKV"), ("Bob", "CompanyKV"),
                ("Bob", "BobKV"), ("Eve", "StrangerKV"))]
    filed = json.load(open(os.path.join(SEG, "views.json")))

    bob = renders[0]
    want_rows = [("BobKV", "personal", "owner"),
                 ("FamilyKV", "family", "co_owner"),
                 ("CompanyKV", "company", "employee")]
    check("Bob's rows are exactly the affiliations in force, class and role per row",
          [(r["kv"], r["class"], r["role"]) for r in bob["rows"]] == want_rows)

    check("exclusions are derived and named: StrangerKV KNOCKED, RevokedKV REVOKED, no rows for either",
          {e["kv"]: e["standing"] for e in bob["excluded"]}
          == {"StrangerKV": "KNOCKED", "RevokedKV": "REVOKED"})

    check("role in force follows the selection; rows identical across Bob's three renders",
          [r["role_in_force"] for r in renders[:3]]
          == ["co_owner", "employee", "owner"]
          and renders[0]["rows"] == renders[1]["rows"] == renders[2]["rows"])

    eve = renders[3]
    check("holder-relativity: Eve's header over the same records shows StrangerKV/member and none of Bob's granted rows",
          [(r["kv"], r["role"]) for r in eve["rows"]] == [("StrangerKV", "member")]
          and eve["role_in_force"] == "member")

    check("the filed views equal the re-derived renders, faced files unchanged across the battery",
          renders == filed["renders"] and filed["faced_unchanged"] is True)

    def digests():
        return {name: hashlib.sha256(
            open(os.path.join(FIX, name), "rb").read()).hexdigest()
            for name in FACED}
    d0 = digests()
    for h, s in (("Bob", "FamilyKV"), ("Eve", "StrangerKV")):
        inst.render(h, s)
    check("renders are view acts: faced chain files byte-identical before and after",
          digests() == d0)

    # freshness: a superseding grant on a scratch copy changes the next
    # render, with a brand-new instance and no header-side state
    tmp = tempfile.mkdtemp(prefix="header-fresh-")
    faced2 = []
    for name in FACED:
        dst = os.path.join(tmp, name)
        shutil.copy(os.path.join(FIX, name), dst)
        faced2.append((name, dst))
    entries = load(os.path.join(tmp, "company_kv.jsonl"))
    knock = next(e for e in entries if e["payload"].get("kind") == "KNOCK")
    payload = {"kind": "MEMBER_GRANT", "member": "Bob", "org": "CompanyKV",
               "role": "administrator", "answers": knock["hash"], "by": "Carol"}
    seq = len(entries) + 1
    prev = entries[-1]["hash"]
    entries.append({"seq": seq, "prev": prev, "payload": payload,
                    "hash": entry_hash(seq, prev, payload)})
    with open(os.path.join(tmp, "company_kv.jsonl"), "w") as f:
        for e in entries:
            f.write(canon(e) + "\n")
    fresh = inst_mod.HeaderInstance(faced2).render("Bob", "CompanyKV")
    shutil.rmtree(tmp)
    check("freshness: after a superseding grant, the next render shows administrator with no header-side update",
          fresh["role_in_force"] == "administrator"
          and any(r["kv"] == "CompanyKV" and r["role"] == "administrator"
                  for r in fresh["rows"]))

    import run_battery
    tmp = tempfile.mkdtemp(prefix="header-regen-")
    run_battery.run(tmp)
    ok = (open(os.path.join(SEG, "views.json"), "rb").read()
          == open(os.path.join(tmp, "views.json"), "rb").read())
    shutil.rmtree(tmp)
    check("battery regenerates byte-identical segment outputs", ok)

    print("HEADER REPLAY:", "MATCH" if all(RESULTS) else "NON_MATCH")
    return 0 if all(RESULTS) else 1

if __name__ == "__main__":
    sys.exit(main())
