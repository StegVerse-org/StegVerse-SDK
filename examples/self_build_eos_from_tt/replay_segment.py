#!/usr/bin/env python3
"""EOS stage replay: the verification of the EOS stage segment.

Recomputes everything the segment claims, from the packaged files alone:
the table's conformance, the fixture chains, the answer chains, every
citation and fragment against the records they name, the open-matter
docketing, the Hive OFF chain's zero attribution (verified standalone,
in a directory containing nothing else), the scope refusal, the meter,
and a full regeneration of the battery requiring byte-identical chains.
Prints EOS STAGE REPLAY: MATCH on success. Standard library only.
"""
import hashlib, importlib.util, json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SEG = os.path.join(HERE, "segment")
FIX = os.path.join(HERE, "fixture")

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

def head(entries):
    return entries[-1]["hash"] if entries else "GENESIS"

RESULTS = []
def check(name, good):
    RESULTS.append(good)
    print(("PASS" if good else "FAIL"), name)
    return good

def main():
    sys.path.insert(0, HERE)
    import check_table

    # 1. table conformant
    check("table conformant, digest recomputes",
          check_table.check(os.path.join(HERE, "eos_table_gen01.json")))

    chamber = load(os.path.join(FIX, "chamber_chain.jsonl"))
    kv = load(os.path.join(FIX, "kv_chain.jsonl"))
    other = load(os.path.join(FIX, "other_kv_chain.jsonl"))
    shared0 = load(os.path.join(FIX, "shared_history.jsonl"))
    answers = load(os.path.join(SEG, "answers.jsonl"))
    off = load(os.path.join(SEG, "off_chain.jsonl"))
    shared1 = load(os.path.join(SEG, "shared_history.jsonl"))

    # 2. fixture chains replay
    check("fixture chains replay (chamber, kv, other-kv, shared history)",
          all(verify(c) for c in (chamber, kv, other, shared0)))

    # 3. segment chains replay
    check("segment chains replay (answers, off, post-run shared history)",
          all(verify(c) for c in (answers, off, shared1)))

    # record universe for citations: fixture records + the segment's own chains
    records = {}
    for c in (chamber, kv, shared0):
        for e in c:
            records[e["hash"]] = e["payload"]
    chains_by_member = {}
    for name, c in (("chamber", chamber), ("kv", kv), ("shared", shared0)):
        for e in c:
            chains_by_member[e["hash"]] = c

    def derived_value(frag):
        rec_hash, field = frag["record"], frag["field"]
        chain = chains_by_member.get(rec_hash)
        if field == "derived.count":
            return len(chain) if chain else None
        if field == "derived.head":
            return head(chain) if chain else None
        if field == "derived.state":
            payload = records.get(rec_hash, {})
            matter = payload.get("matter")
            det = any(e["payload"].get("kind") == "DETERMINATION"
                      and e["payload"].get("matter") == matter for e in chamber)
            return "DETERMINED" if det else "OPEN"
        return None

    spec = importlib.util.spec_from_file_location(
        "eos_instance_seg", os.path.join(SEG, "eos_instance.py"))
    inst = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inst)

    ans = {e["payload"]["qid"]: e for e in answers if "qid" in e["payload"]}
    ans.update({e["payload"]["qid"]: e for e in off if "qid" in e["payload"]})

    # 4 + 5. citations recompute; fragments trace; text re-renders
    ok_cite, ok_trace = True, True
    for e in answers + off:
        p = e["payload"]
        if p.get("kind") != "ANSWER":
            continue
        for c in p["citations"]:
            if c not in records and c not in {x["hash"] for x in answers}:
                ok_cite = False
        for f in p["fragments"]:
            if f["field"].startswith("derived."):
                want = derived_value(f)
            else:
                want = records.get(f["record"], {}).get(f["field"])
            if want != f["value"]:
                ok_trace = False
        if inst.render(p["template"], p["fragments"]) != p["text"]:
            ok_trace = False
    check("every answer's citations recompute against the fixture records", ok_cite)
    check("every answer's fragments trace to its citations and its text re-renders", ok_trace)

    # 6. deep: lane-query receipt precedes and its inputs match
    lane = next((e for e in answers if e["payload"].get("kind") == "LANE_QUERY"), None)
    q4 = ans.get("Q4")
    ok = (lane is not None and q4 is not None and lane["seq"] < q4["seq"]
          and q4["payload"]["citations"][0] == lane["hash"]
          and q4["payload"]["citations"][1:] == lane["payload"]["inputs"])
    check("deep answer is preceded by its lane-query receipt, inputs matching", ok)

    # 7. open matter: docketed, never answered; derived docket agrees
    q5 = ans.get("Q5")
    docket = json.load(open(os.path.join(SEG, "docket.json")))
    ok = (q5 is not None and q5["payload"]["kind"] == "OPEN_MATTER"
          and not any(e["payload"].get("kind") == "ANSWER" and e["payload"].get("qid") == "Q5"
                      for e in answers)
          and any(m["matter"] == q5["payload"]["matter_id"] and m["state"] == "OPEN"
                  for m in docket["matters"])
          and docket["open"] == sum(1 for m in docket["matters"] if m["state"] == "OPEN")
          and docket["determined"] == sum(1 for m in docket["matters"] if m["state"] == "DETERMINED"))
    check("open-matter question produced a docket entry and no answer", ok)

    # 8. Hive ON: cited the standing history; the act joined it
    q6 = ans.get("Q6")
    ok = (q6 is not None and shared0[-1]["hash"] in q6["payload"]["citations"]
          and len(shared1) == len(shared0) + 1
          and shared1[-1]["payload"].get("via") == q6["hash"])
    check("Hive ON answer cites the shared history and its act joined it", ok)

    # 9. Hive OFF: zero attribution, verified standalone
    off_bytes = open(os.path.join(SEG, "off_chain.jsonl"), "rb").read().decode()
    shared_digests = [e["hash"] for e in shared0] + [e["hash"] for e in shared1]
    marker = shared0[0]["payload"]["answer_text"]
    tmp = tempfile.mkdtemp(prefix="eos-off-")
    shutil.copy(os.path.join(SEG, "off_chain.jsonl"), os.path.join(tmp, "off_chain.jsonl"))
    standalone = verify(load(os.path.join(tmp, "off_chain.jsonl")))
    shutil.rmtree(tmp)
    ok = (standalone and off and off[0]["prev"] == "GENESIS"
          and not any(d in off_bytes for d in shared_digests)
          and marker not in off_bytes)
    check("Hive OFF chain carries zero shared-history attribution and replays standalone", ok)

    # 10. scope refusal; the unconnected KV's content appears nowhere
    q8 = ans.get("Q8")
    seg_bytes = ""
    for name in os.listdir(SEG):
        if name.endswith((".jsonl", ".json")):
            seg_bytes += open(os.path.join(SEG, name)).read()
    ok = (q8 is not None and q8["payload"]["kind"] == "REFUSAL"
          and q8["payload"]["failed_predicate"] == "NOT_CONNECTED"
          and "OTHERKV-UNCONNECTED-MARKER" not in seg_bytes)
    check("unconnected-KV query refused; no OtherKV content in any segment output", ok)

    # 11. metering recomputed across both chains
    acts = [e for c in (answers, off) for e in c
            if e["payload"].get("kind") in ("ANSWER", "OPEN_MATTER", "REFUSAL")]
    positions = sorted(e["payload"]["meter"]["position"] for e in acts)
    ok = (positions == list(range(1, len(acts) + 1))
          and all(e["payload"]["meter"]["limit"] == 10 for e in acts))
    check("metering recomputed: %d query acts, positions 1..%d, none over the limit"
          % (len(acts), len(acts)), ok)

    # 12. regeneration byte-identity
    import run_battery
    tmp = tempfile.mkdtemp(prefix="eos-regen-")
    run_battery.run(tmp)
    ok = True
    for name in ("answers.jsonl", "off_chain.jsonl", "shared_history.jsonl", "docket.json"):
        a = open(os.path.join(SEG, name), "rb").read()
        b = open(os.path.join(tmp, name), "rb").read()
        ok &= a == b
    shutil.rmtree(tmp)
    check("battery regenerates byte-identical segment chains", ok)

    print("EOS STAGE REPLAY:", "MATCH" if all(RESULTS) else "NON_MATCH")
    return 0 if all(RESULTS) else 1

if __name__ == "__main__":
    sys.exit(main())
