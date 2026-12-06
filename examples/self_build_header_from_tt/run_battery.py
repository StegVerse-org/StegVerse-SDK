#!/usr/bin/env python3
"""Header battery driver.

Generates the header instance from the table alone, faces it with the
fixture's five KV records, and runs four renders: the holder Bob with
three different selections (the role in force following the selection,
the rows unchanged), and a second holder, Eve, over the same records
(a different header from the same faced state). The fixture files'
digests are recorded before and after the renders, proving the view
acts appended nothing. Writes the segment outputs (the renders, the
generated instance) into the segment directory. Deterministic.
Standard library only.
"""
import hashlib, importlib.util, json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FACED = ["bob_kv.jsonl", "family_kv.jsonl", "company_kv.jsonl",
         "stranger_kv.jsonl", "revoked_kv.jsonl"]
RENDERS = [("Bob", "FamilyKV"), ("Bob", "CompanyKV"), ("Bob", "BobKV"),
           ("Eve", "StrangerKV")]

def _load_instance(path):
    spec = importlib.util.spec_from_file_location("header_instance", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def _digests(fixture_dir):
    out = {}
    for name in FACED:
        out[name] = hashlib.sha256(
            open(os.path.join(fixture_dir, name), "rb").read()).hexdigest()
    return out

def run(segment_dir):
    sys.path.insert(0, HERE)
    import check_table, generate_header
    table_path = os.path.join(HERE, "header_table_gen01.json")
    if not check_table.check(table_path):
        raise SystemExit("table NON_CONFORMANT; battery not run")
    work = tempfile.mkdtemp(prefix="header-proof-")
    instance_path = os.path.join(work, "header_instance.py")
    generate_header.generate(table_path, instance_path)
    fixture_dir = os.path.join(HERE, "fixture")
    before = _digests(fixture_dir)
    mod = _load_instance(instance_path)
    inst = mod.HeaderInstance(
        [(name, os.path.join(fixture_dir, name)) for name in FACED])
    renders = [inst.render(holder, selected) for holder, selected in RENDERS]
    after = _digests(fixture_dir)
    views = {"renders": renders,
             "faced_digests_before": before, "faced_digests_after": after,
             "faced_unchanged": before == after}
    os.makedirs(segment_dir, exist_ok=True)
    shutil.copy(instance_path, os.path.join(segment_dir, "header_instance.py"))
    with open(os.path.join(segment_dir, "views.json"), "w") as f:
        json.dump(views, f, indent=1, ensure_ascii=False)
        f.write("\n")
    shutil.rmtree(work)
    return views

if __name__ == "__main__":
    seg = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "segment")
    v = run(seg)
    print("battery complete ->", seg,
          "| Bob rows:", len(v["renders"][0]["rows"]),
          "| faced unchanged:", v["faced_unchanged"])
