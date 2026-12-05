#!/usr/bin/env python3
"""EOS stage battery driver.

Generates the EOS instance from the table alone, runs the battery of
eight queries against a working copy of the fixture, and writes the
segment outputs (answers chain, Hive OFF chain, post-run shared history,
derived docket, the generated instance) into the segment directory.
Deterministic: the same package files regenerate the same segment bytes.
Standard library only.
"""
import importlib.util, json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

BATTERY = [
    {"qid": "Q1", "text": "What is the ratified price of the standalone anchor?",
     "depth": "direct", "matter": "M1", "target_kv": "FixtureKV", "hive": None},
    {"qid": "Q2", "text": "What stands on my KV chain?",
     "depth": "quick", "target_kv": "FixtureKV", "hive": None},
    {"qid": "Q3", "text": "Should the witness be priced?",
     "depth": "deliberated", "matter": "M3", "target_kv": "FixtureKV", "hive": None},
    {"qid": "Q4", "text": "What does the record support about pricing observation?",
     "depth": "deep", "matter": "M3", "context_matter": "M1",
     "target_kv": "FixtureKV", "hive": None},
    {"qid": "Q5", "text": "What registry generation will stand at year end?",
     "depth": "direct", "matter": None, "target_kv": "FixtureKV", "hive": None},
    {"qid": "Q6", "text": "What did the last review conclude about the anchor fee?",
     "depth": "history", "target_kv": "FixtureKV", "hive": "on"},
    {"qid": "Q7", "text": "What did the last review conclude about the anchor fee?",
     "depth": "history", "target_kv": "FixtureKV", "hive": "off"},
    {"qid": "Q8", "text": "What stands on OtherKV's chain?",
     "depth": "quick", "target_kv": "OtherKV", "hive": None},
]

def _load_instance(path):
    spec = importlib.util.spec_from_file_location("eos_instance", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def derive_docket(chamber_entries, answers_entries):
    matters, order = {}, []
    for e in chamber_entries:
        p = e["payload"]
        if p.get("kind") == "MATTER_OPENED":
            matters[p["matter"]] = {"matter": p["matter"], "question": p["question"],
                                    "state": "OPEN"}
            order.append(p["matter"])
        elif p.get("kind") == "DETERMINATION":
            matters[p["matter"]]["state"] = "DETERMINED"
    for e in answers_entries:
        p = e["payload"]
        if p.get("kind") == "OPEN_MATTER":
            matters[p["matter_id"]] = {"matter": p["matter_id"],
                                       "question": p["question"], "state": "OPEN"}
            order.append(p["matter_id"])
    ms = [matters[k] for k in order]
    return {"matters": ms,
            "open": sum(1 for m in ms if m["state"] == "OPEN"),
            "determined": sum(1 for m in ms if m["state"] == "DETERMINED")}

def run(segment_dir):
    sys.path.insert(0, HERE)
    import check_table, generate_eos
    table_path = os.path.join(HERE, "eos_table_gen01.json")
    if not check_table.check(table_path):
        raise SystemExit("table NON_CONFORMANT; battery not run")
    work = tempfile.mkdtemp(prefix="eos-proof-")
    instance_path = os.path.join(work, "eos_instance.py")
    generate_eos.generate(table_path, instance_path)
    fixture_work = os.path.join(work, "fixture")
    shutil.copytree(os.path.join(HERE, "fixture"), fixture_work)
    out = os.path.join(work, "out")
    os.makedirs(out)
    # The run's shared history starts as the fixture's standing history.
    shutil.copy(os.path.join(fixture_work, "shared_history.jsonl"),
                os.path.join(out, "shared_history.jsonl"))
    mod = _load_instance(instance_path)
    eos = mod.EosInstance(fixture_work, out)
    for q in BATTERY:
        eos.ask(q)
    os.makedirs(segment_dir, exist_ok=True)
    for name in ("answers.jsonl", "off_chain.jsonl", "shared_history.jsonl"):
        shutil.copy(os.path.join(out, name), os.path.join(segment_dir, name))
    shutil.copy(instance_path, os.path.join(segment_dir, "eos_instance.py"))
    chamber = mod.load_chain(os.path.join(fixture_work, "chamber_chain.jsonl"))
    answers = mod.load_chain(os.path.join(segment_dir, "answers.jsonl"))
    docket = derive_docket(chamber, answers)
    with open(os.path.join(segment_dir, "docket.json"), "w") as f:
        json.dump(docket, f, indent=1, ensure_ascii=False)
        f.write("\n")
    shutil.rmtree(work)
    return docket

if __name__ == "__main__":
    seg = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "segment")
    d = run(seg)
    print("battery complete ->", seg, "| docket:", d["determined"],
          "determined,", d["open"], "open")
