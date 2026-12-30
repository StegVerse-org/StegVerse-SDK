"""Named conformance checks of the derivation machinery, with negative controls.

Each check builds a small specimen in a temporary directory.
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from .metrics import evaluate
from .render import ConversionRefused, check_completeness, convert, render
from .table import DigestMismatch, extract_table, load_verified_table, write_table

SOURCE = '''"""Specimen door."""
DISPOSITIONS = ("SHUT", "OPEN")


class Door:
    def __init__(self):
        self.state = "SHUT"

    def open(self, key):
        if self.state != "SHUT":
            raise ValueError("not shut")
        if not key:
            raise PermissionError("no key")
        self.state = "OPEN"

    def label(self):
        return "door"
'''

CHECKS = '''def check_open():
    door = Door()
    door.open(True)


def check_refuses_without_key():
    Door().open(False)
'''


def specimen(root: Path) -> Path:
    """Write a build whose record satisfies both metric families."""
    (root / "door.py").write_text(SOURCE, encoding="utf-8")
    (root / "validate_door.py").write_text(CHECKS, encoding="utf-8")
    _dump(root / "derivation.json", {
        "build_id": "DOOR", "sources": ["door.py"], "check_sources": ["validate_door.py"],
        "carriers": ["lane-a", "lane-b", "lane-c"],
        "negative_controls": ["check_refuses_without_key"],
    })
    write_table(root)
    table = load_verified_table(root)
    entries = [
        {"transition": row["id"], "from": row["from"], "to": row["to"], "outcome": "ADMITTED"}
        for row in table["transitions"]
    ]
    entries.append({"control": "check_refuses_without_key", "outcome": "REFUSED"})
    receipt = {
        "determination": "VERIFIED", "folds": {"replay": "MATCH"},
        "predicates": {item["id"]: "MET" for item in table["predicates"]},
    }
    _dump(root / "RECORD.json", {
        "table_digest": table["table_digest"],
        "check_results": [{"name": item["name"], "result": "PASS"} for item in table["named_checks"]],
        "receipts": [{"carrier": "lane-a", **receipt}, {"carrier": "lane-b", **receipt}],
        "absent_carriers": ["lane-c"],
        "entries": entries,
    })
    return root


def _dump(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def _edit(path: Path, change) -> None:
    value = json.loads(path.read_text(encoding="utf-8"))
    change(value)
    _dump(path, value)


def _refused(root: Path, metric: str) -> None:
    try:
        convert(root)
    except ConversionRefused as exc:
        assert exc.unmet == [metric], exc.unmet
        assert not (root / "DOOR.diathesis.md").exists(), "refused conversion wrote a rendering"
        return
    raise AssertionError(f"conversion was not refused for {metric}")


def _hard_stops(root: Path) -> None:
    for action in (render, convert):
        try:
            action(root)
        except DigestMismatch:
            continue
        raise AssertionError(f"{action.__name__} did not hard-stop")


def check_table_extracted_and_fingerprinted(root: Path) -> None:
    table = load_verified_table(root)
    assert table == extract_table(root)
    moves = {(row["from"], row["to"]) for row in table["transitions"]}
    assert moves == {("*", "SHUT"), ("SHUT", "OPEN")}, moves
    assert [item["expression"] for item in table["predicates"]] == ["not (not key)"]
    assert table["disposition_grammar"][0]["values"] == ["OPEN", "SHUT"]


def check_satisfied_record_converts_to_receipted_pair(root: Path) -> None:
    source = (root / "door.py").read_bytes()
    pair = convert(root)
    assert pair["metrics"]["verdict"] == "SATISFIED"
    assert pair["metrics"]["absent_carriers"] == ["lane-c"]
    assert pair["completeness"]["complete"] and pair["completeness"]["unrendered"]
    assert (root / "PAIR__DOOR.json").exists()
    assert (root / "door.py").read_bytes() == source, "conversion changed the source"
    assert render(root) == (root / "DOOR.diathesis.md").read_text(encoding="utf-8")


def check_refuses_failed_named_check(root: Path) -> None:
    _edit(root / "RECORD.json", lambda record: record["check_results"][0].update(result="FAIL"))
    _refused(root, "correctness.named_checks")


def check_refuses_disagreeing_folds(root: Path) -> None:
    _edit(root / "RECORD.json", lambda record: record["receipts"][1].update(folds={"replay": "DIFFER"}))
    _refused(root, "correctness.folds_agree")


def check_refuses_grammar_violation(root: Path) -> None:
    entry = {"transition": "T-unknown", "outcome": "ADMITTED"}
    _edit(root / "RECORD.json", lambda record: record["entries"].append(entry))
    _refused(root, "correctness.grammar_violations")


def check_refuses_control_held_only_in_harness(root: Path) -> None:
    _edit(root / "RECORD.json", lambda record: record["entries"].pop())
    _refused(root, "correctness.negative_controls")


def check_refuses_unexercised_transition(root: Path) -> None:
    _edit(root / "RECORD.json", lambda record: record["entries"].pop(0))
    _refused(root, "completeness.transitions_exercised")


def check_refuses_silent_predicate(root: Path) -> None:
    _edit(root / "RECORD.json", lambda record: [r.update(predicates={}) for r in record["receipts"]])
    _refused(root, "completeness.predicates_standing")


def check_refuses_unnamed_absent_carrier(root: Path) -> None:
    _edit(root / "RECORD.json", lambda record: record.update(absent_carriers=[]))
    _refused(root, "completeness.carriers_filed")
    assert evaluate(root)["absent_carriers"] == ["lane-c"]


def check_refuses_tampered_table_digest(root: Path) -> None:
    _edit(root / "TRANSITION__TABLE__DOOR.json", lambda table: table.update(table_digest="sha256:0"))
    _hard_stops(root)


def check_refuses_tampered_table_body(root: Path) -> None:
    _edit(root / "TRANSITION__TABLE__DOOR.json", lambda table: table["transitions"].pop())
    _hard_stops(root)


def check_refuses_changed_source(root: Path) -> None:
    (root / "door.py").write_text(SOURCE + "\n# changed\n", encoding="utf-8")
    _hard_stops(root)


def check_incomplete_rendering_is_named(root: Path) -> None:
    rendering = render(root)
    assert check_completeness(root, rendering)["complete"]
    lines = [line for line in rendering.split("\n") if "door.py::Door.label" not in line]
    account = check_completeness(root, "\n".join(lines))
    assert not account["complete"]
    assert account["missing"] == ["element door.py::Door.label"], account["missing"]


def check_disjunctive_guard_keeps_source_states(root: Path) -> None:
    (root / "door.py").write_text(
        SOURCE + "\n    def reset(self):\n        if self.state == \"OPEN\" or self.state == \"AJAR\":\n"
        "            self.state = \"SHUT\"\n",
        encoding="utf-8",
    )
    moves = {(row["from"], row["to"]) for row in extract_table(root)["transitions"] if row["block"] == "Door.reset"}
    assert moves == {("AJAR", "SHUT"), ("OPEN", "SHUT")}, moves


def check_nonliteral_destination_is_named(root: Path) -> None:
    (root / "door.py").write_text(
        SOURCE + "\n    def force(self, target):\n        self.state = target\n", encoding="utf-8"
    )
    write_table(root)
    account = check_completeness(root, render(root))
    gaps = {item["element"]: item["gap"] for item in account["unrendered"]}
    assert gaps["door.py::Door.force"] == "destination is not a literal: target", gaps


CHECKS_OF_RECORD = tuple(
    value for name, value in list(globals().items()) if name.startswith("check_") and name != "check_completeness"
)


def run_check(check) -> None:
    with tempfile.TemporaryDirectory() as directory:
        check(specimen(Path(directory)))


def run_conformance() -> list[tuple[str, str, str]]:
    """Run every named check and report each one individually."""
    results = []
    for check in CHECKS_OF_RECORD:
        try:
            run_check(check)
        except Exception as exc:  # each failure is reported under its own name
            results.append((check.__name__, "FAIL", f"{type(exc).__name__}: {exc}"))
        else:
            results.append((check.__name__, "PASS", ""))
    return results
