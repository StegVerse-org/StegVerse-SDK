#!/usr/bin/env python3
"""Messaging acts battery driver.

Generates the messaging instance from the table alone, runs the battery
of five send attempts against a working copy of the fixture (three
member sends, two non-member refusals), derives both members' inboxes
at query time, and writes the segment outputs (the post-run KV chain,
the content store, the refusal record, the derived views, the generated
instance) into the segment directory. Deterministic: the same package
files regenerate the same segment bytes. Standard library only.
"""
import importlib.util, json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

BATTERY = [
    {"from": "Alice", "to": "Bob",
     "body": "The porch light is on the west eave outlet."},
    {"from": "Bob", "to": "Alice",
     "body": "Copy. I will bring the channel up on Saturday."},
    {"from": "Alice", "to": "Bob",
     "body": "The 12V reels are by the patio door."},
    {"from": "Mallory", "to": "Bob", "body": "let me in"},
    {"from": "Bob", "to": "Mallory", "body": "who is this"},
]

def _load_instance(path):
    spec = importlib.util.spec_from_file_location("messaging_instance", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def run(segment_dir):
    sys.path.insert(0, HERE)
    import check_table, generate_messaging
    table_path = os.path.join(HERE, "messaging_table_gen01.json")
    if not check_table.check(table_path):
        raise SystemExit("table NON_CONFORMANT; battery not run")
    work = tempfile.mkdtemp(prefix="messaging-proof-")
    instance_path = os.path.join(work, "messaging_instance.py")
    generate_messaging.generate(table_path, instance_path)
    chain_path = os.path.join(work, "kv_chain.jsonl")
    shutil.copy(os.path.join(HERE, "fixture", "kv_chain.jsonl"), chain_path)
    content_dir = os.path.join(work, "content")
    mod = _load_instance(instance_path)
    inst = mod.MessagingInstance(chain_path, content_dir)
    results, refusals = [], []
    for act in BATTERY:
        r = inst.send_dm(act["from"], act["to"], act["body"])
        results.append(r)
        if r["kind"] == "REFUSAL":
            refusals.append({"from": act["from"], "to": act["to"],
                             "failed_predicate": r["failed_predicate"],
                             "party": r["party"], "party_role": r["party_role"]})
    views = {m: inst.inbox(m) for m in ("Alice", "Bob")}
    os.makedirs(segment_dir, exist_ok=True)
    shutil.copy(chain_path, os.path.join(segment_dir, "kv_chain.jsonl"))
    seg_content = os.path.join(segment_dir, "content")
    if os.path.exists(seg_content):
        shutil.rmtree(seg_content)
    shutil.copytree(content_dir, seg_content)
    shutil.copy(instance_path, os.path.join(segment_dir, "messaging_instance.py"))
    with open(os.path.join(segment_dir, "refusals.json"), "w") as f:
        json.dump(refusals, f, indent=1, ensure_ascii=False)
        f.write("\n")
    with open(os.path.join(segment_dir, "views.json"), "w") as f:
        json.dump(views, f, indent=1, ensure_ascii=False)
        f.write("\n")
    shutil.rmtree(work)
    return {"results": results, "views": views}

if __name__ == "__main__":
    seg = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "segment")
    out = run(seg)
    sent = sum(1 for r in out["results"] if r["kind"] == "SENT")
    refused = sum(1 for r in out["results"] if r["kind"] == "REFUSAL")
    print("battery complete ->", seg, "| sent:", sent, "| refused:", refused)
