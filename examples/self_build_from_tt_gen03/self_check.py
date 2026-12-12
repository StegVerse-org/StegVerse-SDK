#!/usr/bin/env python3
"""Verify package members, the GEN 04 table digest and the filed identity."""
import hashlib
import json
import sys

from build_manifest import HERE, MEMBERS


def main():
    ok = True

    def gate(name, passed):
        nonlocal ok
        ok &= bool(passed)
        print(("PASS" if passed else "FAIL"), name)

    manifest = json.loads((HERE / "MANIFEST__GEN03.json").read_text())
    entries = manifest["members"]
    gate("manifest names exactly the package members",
         len(entries) == len(MEMBERS) and {m["path"] for m in entries} == set(MEMBERS))
    for member in entries:
        path = HERE / member["path"]
        if member["path"] not in MEMBERS or not path.is_file():
            gate(f"member {member['path']}", False)
            continue
        data = path.read_bytes()
        gate(f"member {member['path']}", len(data) == member["size"]
             and hashlib.sha256(data).hexdigest() == member["sha256"])

    table = json.loads((HERE / "transition_table_gen04.json").read_text())
    segment = json.loads((HERE / "segment.json").read_text())
    aspects = [{**aspect, "rows": [row["row_digest"] for row in aspect["rows"]]}
               for aspect in table["aspects"]]
    canonical = json.dumps({"aspects": aspects}, sort_keys=True, separators=(",", ":")).encode()
    digest = "sha256:" + hashlib.sha256(canonical).hexdigest()
    gate("GEN 04 table digest recomputes", table["table_digest"] == digest)
    gate("segment records GEN 04 table digest", segment["final_state"]["table_digest"] == digest)
    chain = [json.loads(line) for line in (HERE / "crossings/run03_gen04_chain.jsonl").read_text().splitlines()]
    identities = [entry["content"]["member"]["identity"] for entry in chain
                  if entry["content"].get("member", {}).get("form") == "identity_binding"]
    identity = hashlib.sha256((digest + "|library replay").encode()).hexdigest()
    gate("filed identity derives from GEN 04 table digest", identities == [identity])
    print("SELF-CHECK PASS" if ok else "SELF-CHECK FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
