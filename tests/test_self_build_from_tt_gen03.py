import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
FILED = ROOT / "examples/self_build_from_tt_gen02"
PACKAGE = ROOT / "examples/self_build_from_tt_gen03"
DIGEST = "sha256:fcd31cd3ceab9c7dcbba1128297605927c86fe766525db3feca0d69fc2363042"
IDENTITY = "43d8d97df86a01696c7d178e1442059ac9464bb226b779c871cb521c80fc08d9"


def run(package, script):
    return subprocess.run([sys.executable, "-B", str(package / script)],
                          capture_output=True, text=True)


def test_filed_content_and_canonical_digest():
    for name in ("transition_table_gen03.json", "transition_table_gen04.json",
                 "segment.json", "crossings/run02_gen03_chain.jsonl",
                 "crossings/run03_gen04_chain.jsonl"):
        assert (PACKAGE / name).read_bytes() == (FILED / name).read_bytes()

    table = json.loads((PACKAGE / "transition_table_gen04.json").read_text())
    segment = json.loads((PACKAGE / "segment.json").read_text())
    aspects = [{**aspect, "rows": [row["row_digest"] for row in aspect["rows"]]}
               for aspect in table["aspects"]]
    canonical = json.dumps({"aspects": aspects}, sort_keys=True, separators=(",", ":")).encode()
    assert "sha256:" + hashlib.sha256(canonical).hexdigest() == DIGEST
    assert table["table_digest"] == segment["final_state"]["table_digest"] == DIGEST
    assert hashlib.sha256((DIGEST + "|library replay").encode()).hexdigest() == IDENTITY
    chain = [json.loads(line) for line in (PACKAGE / "crossings/run03_gen04_chain.jsonl").read_text().splitlines()]
    assert [entry["content"]["member"]["identity"] for entry in chain
            if entry["content"].get("member", {}).get("form") == "identity_binding"] == [IDENTITY]


def test_package_manifest_and_replay(tmp_path):
    package = tmp_path / "package"
    shutil.copytree(PACKAGE, package)
    original = (package / "MANIFEST__GEN03.json").read_bytes()
    assert run(package, "build_manifest.py").returncode == 0
    assert (package / "MANIFEST__GEN03.json").read_bytes() == original
    check = run(package, "self_check.py")
    assert check.returncode == 0, check.stdout + check.stderr
    replay = run(package, "replay_segment.py")
    assert replay.returncode == 0, replay.stdout + replay.stderr
    assert "SEGMENT REPLAY: MATCH" in replay.stdout


def test_self_check_rejects_bad_manifest_and_recorded_digest(tmp_path):
    package = tmp_path / "package"
    shutil.copytree(PACKAGE, package)
    table_path = package / "transition_table_gen04.json"
    table = json.loads(table_path.read_text())
    table["table_digest"] = DIGEST.replace("db3feca", "db3eca")
    table_path.write_text(json.dumps(table))
    assert run(package, "self_check.py").returncode != 0
    assert run(package, "build_manifest.py").returncode == 0
    check = run(package, "self_check.py")
    assert check.returncode != 0
    assert "FAIL GEN 04 table digest recomputes" in check.stdout
