#!/usr/bin/env python3
"""Messaging acts replay: the verification of the messaging segment.

Recomputes everything the segment claims, from the packaged files
alone: the table's conformance, the fixture and segment chains, the
send/delivery pairing, the membership derivation, both inboxes
re-derived from the segment chain and content store, the refusal
record against the membership derivation, the absence of any READ act,
the body digests, a tamper case, and a full regeneration of the
battery requiring byte-identical segment outputs. Prints MESSAGING
ACTS REPLAY: MATCH on success. Standard library only.
"""
import hashlib, importlib.util, json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SEG = os.path.join(HERE, "segment")
FIX = os.path.join(HERE, "fixture")

def canon(o):
    return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)

def entry_hash(seq, prev, payload):
    return hashlib.sha256(canon({"seq": seq, "prev": prev, "payload": payload}).encode()).hexdigest()

def body_digest(body):
    return "sha256:" + hashlib.sha256(body.encode()).hexdigest()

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

    # 1. table conformant
    check("table conformant, digest recomputes",
          check_table.check(os.path.join(HERE, "messaging_table_gen01.json")))

    fixture = load(os.path.join(FIX, "kv_chain.jsonl"))
    segment = load(os.path.join(SEG, "kv_chain.jsonl"))

    # 2. fixture chain replays; segment extends it untouched
    check("fixture chain replays; segment chain replays",
          verify(fixture) and verify(segment)
          and segment[:len(fixture)] == fixture)

    sends = [(i, e) for i, e in enumerate(segment)
             if e["payload"].get("kind") == "SEND"]
    pairs = [e for e in segment if e["payload"].get("kind") == "DELIVERY"]

    # 3. pairing: every SEND immediately followed by its DELIVERY pair
    ok = len(pairs) == len(sends)
    for i, e in sends:
        nxt = segment[i + 1] if i + 1 < len(segment) else None
        ok &= (nxt is not None and nxt["payload"].get("kind") == "DELIVERY"
               and nxt["payload"].get("of") == e["hash"]
               and nxt["payload"].get("to") == e["payload"].get("to"))
    check("every SEND is immediately followed by its DELIVERY pair citing its hash", ok)

    # 4. membership derived from the chain's grants
    members = {e["payload"]["member"] for e in segment
               if e["payload"].get("kind") == "MEMBER_GRANT"}
    check("membership derives from chain grants: Alice and Bob, no one else",
          members == {"Alice", "Bob"})

    # 5. inboxes re-derived from the segment chain + content equal views.json
    spec = importlib.util.spec_from_file_location(
        "messaging_instance_seg", os.path.join(SEG, "messaging_instance.py"))
    inst_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inst_mod)
    tmp = tempfile.mkdtemp(prefix="messaging-derive-")
    chain_copy = os.path.join(tmp, "kv_chain.jsonl")
    shutil.copy(os.path.join(SEG, "kv_chain.jsonl"), chain_copy)
    inst = inst_mod.MessagingInstance(chain_copy, os.path.join(SEG, "content"))
    views = {m: inst.inbox(m) for m in ("Alice", "Bob")}
    filed_views = json.load(open(os.path.join(SEG, "views.json")))
    shutil.rmtree(tmp)
    check("both inboxes re-derive from the segment chain and equal the filed views",
          views == filed_views
          and [m["body"] for m in views["Bob"]["messages"]] ==
              ["The porch light is on the west eave outlet.",
               "The 12V reels are by the patio door."]
          and [m["body"] for m in views["Alice"]["messages"]] ==
              ["Copy. I will bring the channel up on Saturday."])

    # 6. refusals: two, both NOT_A_MEMBER, and Mallory touches no entry
    refusals = json.load(open(os.path.join(SEG, "refusals.json")))
    seg_bytes = canon(segment)
    check("two refusals recorded, both NOT_A_MEMBER; no chain entry involves Mallory",
          len(refusals) == 2
          and all(r["failed_predicate"] == "NOT_A_MEMBER" for r in refusals)
          and {r["party"] for r in refusals} == {"Mallory"}
          and "Mallory" not in seg_bytes)

    # 7. read is a derivation: no READ act exists on the chain
    check("no READ entry exists on the chain; the read view left no act",
          not any(e["payload"].get("kind") == "READ" for e in segment)
          and len(segment) == len(fixture) + 2 * len(sends))

    # 8. body digests recompute from the content store
    ok = True
    for _, e in sends:
        bd = e["payload"]["body_digest"]
        path = os.path.join(SEG, "content", bd.split(":", 1)[1] + ".txt")
        ok &= os.path.exists(path) and body_digest(open(path).read()) == bd
    check("every SEND body digest recomputes from the content store", ok)

    # 9. tamper: a body altered in a copy is caught by derivation
    tmp = tempfile.mkdtemp(prefix="messaging-tamper-")
    tchain = os.path.join(tmp, "kv_chain.jsonl")
    shutil.copy(os.path.join(SEG, "kv_chain.jsonl"), tchain)
    tcontent = os.path.join(tmp, "content")
    shutil.copytree(os.path.join(SEG, "content"), tcontent)
    victim = os.listdir(tcontent)[0]
    with open(os.path.join(tcontent, victim), "a") as f:
        f.write(" tampered")
    tinst = inst_mod.MessagingInstance(tchain, tcontent)
    caught = False
    for m in ("Alice", "Bob"):
        try:
            tinst.inbox(m)
        except ValueError:
            caught = True
    shutil.rmtree(tmp)
    check("a tampered body is caught at derivation (digest mismatch)", caught)

    # 10. regeneration byte-identity
    import run_battery
    tmp = tempfile.mkdtemp(prefix="messaging-regen-")
    run_battery.run(tmp)
    ok = True
    for name in ("kv_chain.jsonl", "refusals.json", "views.json"):
        a = open(os.path.join(SEG, name), "rb").read()
        b = open(os.path.join(tmp, name), "rb").read()
        ok &= a == b
    a_files = sorted(os.listdir(os.path.join(SEG, "content")))
    b_files = sorted(os.listdir(os.path.join(tmp, "content")))
    ok &= a_files == b_files
    for name in a_files:
        ok &= (open(os.path.join(SEG, "content", name), "rb").read()
               == open(os.path.join(tmp, "content", name), "rb").read())
    shutil.rmtree(tmp)
    check("battery regenerates byte-identical segment outputs", ok)

    print("MESSAGING ACTS REPLAY:", "MATCH" if all(RESULTS) else "NON_MATCH")
    return 0 if all(RESULTS) else 1

if __name__ == "__main__":
    sys.exit(main())
