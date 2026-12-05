#!/usr/bin/env python3
"""EOS governing-elements table checker: coverage, row digests, table digest.

In the stage pattern (cf. the ladder's check_table.py): every required
aspect and element must be covered, every row digest must recompute from
the row body, and the table digest must recompute from the row digests
and aspect params. Prints TABLE CONFORMANT and exits 0 on success.
Standard library only.
"""
import hashlib, json, sys

def canon(o):
    return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)

def dig(o):
    return "sha256:" + hashlib.sha256(canon(o).encode()).hexdigest()

KEYS = ("aspect", "block", "element", "rule", "binding", "receipt")

REQUIRED = {
    "GROUNDING": ["GROUNDING_SOURCE", "CITATION"],
    "CONNECTION_SCOPE": ["SCOPE", "REFUSAL"],
    "OPEN_MATTER": ["DOCKET", "STANDING"],
    "HIVE": ["HIVE_ON", "HIVE_OFF"],
    "ANSWER_DEPTHS": ["DIRECT", "QUICK", "DELIBERATED", "DEEP"],
    "METERING": ["METER"],
}

def check(path):
    t = json.load(open(path))
    ok = True
    seen = {}
    for a in t["aspects"]:
        seen[a["aspect"]] = []
        for r in a["rows"]:
            seen[a["aspect"]].append(r["element"])
            body = {k: r[k] for k in KEYS}
            good = dig(body) == r["row_digest"] and r["aspect"] == a["aspect"]
            ok &= good
            print(("PASS" if good else "FAIL"), "row", a["aspect"],
                  r["element"], "| digest:", dig(body) == r["row_digest"])
    for aspect, elements in REQUIRED.items():
        for el in elements:
            good = el in seen.get(aspect, [])
            ok &= good
            print(("PASS" if good else "FAIL"), "coverage", aspect, el)
    body = {"spec_id": t["spec"],
            "aspects": [{"aspect": a["aspect"],
                         **({"params": a["params"]} if "params" in a else {}),
                         "rows": [r["row_digest"] for r in a["rows"]]}
                        for a in t["aspects"]]}
    td = dig(body)
    ok &= td == t["table_digest"]
    print(("PASS" if td == t["table_digest"] else "FAIL"), "table digest")
    n = sum(len(a["rows"]) for a in t["aspects"])
    print("TABLE", "CONFORMANT" if ok else "NON_CONFORMANT", "-", n,
          "rows,", len(t["aspects"]), "aspects")
    return ok

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "eos_table_gen01.json"
    sys.exit(0 if check(path) else 1)
