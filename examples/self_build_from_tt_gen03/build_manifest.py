#!/usr/bin/env python3
"""Build the GEN 03 package manifest from the filed package members."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEMBERS = (
    "build_manifest.py",
    "crossings/run02_gen03_chain.jsonl",
    "crossings/run03_gen04_chain.jsonl",
    "expected_result.json",
    "generate_from_tt.py",
    "replay_segment.py",
    "segment.json",
    "self_check.py",
    "transition_table_gen03.json",
    "transition_table_gen04.json",
)


def main():
    members = []
    for name in MEMBERS:
        data = (HERE / name).read_bytes()
        members.append({"path": name, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    manifest = {
        "package": "SELF_BUILD_FROM_TT",
        "generation": "GEN 03",
        "previous_generation": "examples/self_build_from_tt_gen02",
        "generation_note": "Preserves the filed GEN 02 segment and trajectories; checks the canonical GEN 04 table digest and identity. The checked-in GEN 02 already records the correct digest.",
        "verify": ["python3 self_check.py", "python3 replay_segment.py"],
        "members": members,
    }
    (HERE / "MANIFEST__GEN03.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    print("MANIFEST BUILT", len(members), "members")


if __name__ == "__main__":
    main()
