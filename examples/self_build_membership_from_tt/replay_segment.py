#!/usr/bin/env python3
"""Membership replay: the verification of the membership segment.

Recomputes everything the segment claims, from the packaged files
alone: the table's conformance, the fixture and segment chains, the
knock-to-determination citation chain, the role supersession, the
refusal of record, the knock that changed nothing, the revoke, the
roster re-derived from the segment chain, the gated refusals (no
knock, non-owner) against a scratch copy, and a full regeneration of
the battery requiring byte-identical segment outputs. Prints
MEMBERSHIP REPLAY: MATCH on success. Standard library only.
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
          check_table.check(os.path.join(HERE, "membership_table_gen01.json")))

    fixture = load(os.path.join(FIX, "org_chain.jsonl"))
    segment = load(os.path.join(SEG, "org_chain.jsonl"))

    # 2. chains replay; fixture prefix untouched
    check("fixture chain replays; segment chain replays and extends it untouched",
          verify(fixture) and verify(segment)
          and segment[:len(fixture)] == fixture)

    spec = importlib.util.spec_from_file_location(
        "membership_instance_seg", os.path.join(SEG, "membership_instance.py"))
    inst_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inst_mod)
    tmp = tempfile.mkdtemp(prefix="membership-derive-")
    chain_copy = os.path.join(tmp, "org_chain.jsonl")
    shutil.copy(os.path.join(SEG, "org_chain.jsonl"), chain_copy)
    inst = inst_mod.MembershipInstance(chain_copy)
    roster = inst.roster()
    filed = json.load(open(os.path.join(SEG, "views.json")))

    # 3. citations: every determination answers a standing knock by hash,
    #    and the knock precedes it
    by_hash = {e["hash"]: e for e in segment}
    ok = True
    for e in segment:
        p = e["payload"]
        if p.get("kind") in ("MEMBER_GRANT", "ADMISSION_REFUSAL"):
            k = by_hash.get(p.get("answers"))
            ok &= (k is not None and k["payload"].get("kind") == "KNOCK"
                   and k["payload"].get("member") == p.get("member")
                   and k["seq"] < e["seq"] and p.get("by") == "Alice")
    check("every grant and refusal cites the knock it answers, knock preceding", ok)

    # 4. supersession: Bob holds two grants; the derived role is the latest
    bob_grants = [e for e in segment if e["payload"].get("kind") == "MEMBER_GRANT"
                  and e["payload"].get("member") == "Bob"]
    check("role supersession: Bob's two grants stand; derived role is co_owner (the latest)",
          len(bob_grants) == 2
          and [g["payload"]["role"] for g in bob_grants] == ["member", "co_owner"]
          and roster["Bob"]["member"] and roster["Bob"]["role"] == "co_owner"
          and roster["Bob"]["governing_entry"] == bob_grants[-1]["hash"])

    # 5. refusal of record: Carol was determined, not ignored
    check("refusal of record: Carol derives REFUSED, not member, role None",
          roster["Carol"]["standing"] == "REFUSED"
          and not roster["Carol"]["member"] and roster["Carol"]["role"] is None)

    # 6. a knock alone changes no standing
    check("knock alone: Dave derives KNOCKED, not member",
          roster["Dave"]["standing"] == "KNOCKED"
          and not roster["Dave"]["member"])

    # 7. revoke ends it: Eve was granted, then revoked
    check("revoke: Eve derives REVOKED, not member, though a grant stands in her history",
          roster["Eve"]["standing"] == "REVOKED" and not roster["Eve"]["member"]
          and any(e["payload"].get("kind") == "MEMBER_GRANT"
                  and e["payload"].get("member") == "Eve" for e in segment))

    # 8. roster re-derived from the segment chain equals the filed views
    check("roster re-derived from the segment chain equals the filed views",
          roster == filed)

    # 9. the gates hold on a scratch copy: no-knock and non-owner attempts
    #    are refused and append nothing
    n0 = len(inst.chain.entries)
    r1 = inst.admit("Alice", "Zed", "member")
    r2 = inst.admit("Mallory", "Dave", "member")
    r3 = inst.admit("Alice", "Dave", "wizard")
    check("gates: NO_KNOCK, NOT_OWNER and UNKNOWN_ROLE attempts refused, chain unchanged",
          r1.get("failed_predicate") == "NO_KNOCK"
          and r2.get("failed_predicate") == "NOT_OWNER"
          and r3.get("failed_predicate") == "UNKNOWN_ROLE"
          and len(inst.chain.entries) == n0)
    refusals = json.load(open(os.path.join(SEG, "refusals.json")))
    check("the battery's two gated refusals are the ones on record",
          [r["failed_predicate"] for r in refusals] == ["NO_KNOCK", "NOT_OWNER"])
    shutil.rmtree(tmp)

    # 10. regeneration byte-identity
    import run_battery
    tmp = tempfile.mkdtemp(prefix="membership-regen-")
    run_battery.run(tmp)
    ok = True
    for name in ("org_chain.jsonl", "refusals.json", "views.json"):
        ok &= (open(os.path.join(SEG, name), "rb").read()
               == open(os.path.join(tmp, name), "rb").read())
    shutil.rmtree(tmp)
    check("battery regenerates byte-identical segment outputs", ok)

    print("MEMBERSHIP REPLAY:", "MATCH" if all(RESULTS) else "NON_MATCH")
    return 0 if all(RESULTS) else 1

if __name__ == "__main__":
    sys.exit(main())
