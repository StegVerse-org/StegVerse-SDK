"""Correctness and completeness verdicts derived from a build's record.

The record (``RECORD.json``)::

    {"table_digest": "sha256:...",
     "check_results": [{"name": "check_x", "result": "PASS"}],
     "receipts": [{"carrier": "A", "determination": "...",
                   "folds": {"replay": "..."}, "predicates": {"P-...": "MET"}}],
     "absent_carriers": ["C"],
     "entries": [{"transition": "T-...", "from": "A", "to": "B",
                  "outcome": "ADMITTED", "control": "check_x"}]}

``entries`` is the accumulated live record. Nothing is taken from a builder's
summary verdict; every metric is recomputed, and nothing passes vacuously.
"""
from __future__ import annotations

from pathlib import Path

from .table import BuildError, DigestMismatch, inside, load_build, load_verified_table, read_json


def _rows(record: dict, key: str) -> list[dict]:
    value = record.get(key, [])
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        raise BuildError(f"record {key} must be a list of objects")
    return value


def _metric(unmet: list[str]) -> dict:
    return {"met": not unmet, "unmet": unmet}


def evaluate(build_dir: Path) -> dict:
    build = load_build(build_dir)
    table = load_verified_table(build_dir)
    record = read_json(inside(build_dir, build["record"]))
    if record.get("table_digest") != table["table_digest"]:
        raise DigestMismatch("record table_digest does not match the transition table")
    results, receipts = _rows(record, "check_results"), _rows(record, "receipts")
    entries = _rows(record, "entries")
    transitions = {row["id"]: row for row in table["transitions"]}
    carriers = build["carriers"]
    determinations = [
        receipt for receipt in receipts
        if receipt.get("carrier") in carriers and receipt.get("determination")
    ]
    filed = {receipt["carrier"] for receipt in determinations}
    named_absent = record.get("absent_carriers", [])
    if not isinstance(named_absent, list):
        raise BuildError("record absent_carriers must be a list")

    names = [check["name"] for check in table["named_checks"]]
    checks = [] if names else ["no named checks"]
    individual = {}
    for name in names:
        found = {str(item.get("result")) for item in results if item.get("name") == name}
        individual[name] = "NOT_RECORDED" if not found else "PASS" if found == {"PASS"} else "FAIL"
        if individual[name] != "PASS":
            checks.append(f"{name}: {individual[name]}")

    folds = [] if filed else ["no carrier folds filed"]
    seen: list[tuple[str, dict]] = []
    for receipt in determinations:
        if not isinstance(receipt.get("folds"), dict) or not receipt["folds"]:
            folds.append(f"{receipt['carrier']}: no folds")
        else:
            seen.append((receipt["carrier"], receipt["folds"]))
    if any(value != seen[0][1] for _, value in seen):
        folds.append("folds disagree across: " + ", ".join(sorted({carrier for carrier, _ in seen})))

    violations = [] if entries else ["live record is empty"]
    exercised = set()
    for index, entry in enumerate(entries):
        outcome = entry.get("outcome")
        if outcome == "REFUSED":
            continue
        row = transitions.get(str(entry.get("transition")))
        if (outcome == "ADMITTED" and row is not None and entry.get("to") == row["to"]
                and row["from"] in ("*", entry.get("from"))):
            exercised.add(row["id"])
        else:
            violations.append(f"entry {index}: {entry.get('transition')} {outcome}")

    controls = [] if build["negative_controls"] else ["no negative controls named"]
    for name in build["negative_controls"]:
        outcomes = {str(item.get("outcome")) for item in entries if item.get("control") == name}
        if name not in names:
            controls.append(f"{name}: not a named check")
        elif outcomes != {"REFUSED"}:
            controls.append(f"{name}: not held in the accumulated record")

    unexercised = [] if transitions else ["transition table is empty"]
    unexercised += [identity for identity in transitions if identity not in exercised]

    standing: set[str] = set()
    for receipt in receipts:
        if receipt.get("carrier") in carriers and isinstance(receipt.get("predicates"), dict):
            standing.update(
                key for key, value in receipt["predicates"].items() if value in ("MET", "UNMET")
            )
    silent = [item["id"] for item in table["predicates"] if item["id"] not in standing]

    absent = [carrier for carrier in carriers if carrier not in filed]
    unaccounted = [] if carriers else ["carrier set is empty"]
    unaccounted += [f"{carrier}: absent and not named" for carrier in absent if carrier not in named_absent]

    families = {
        "correctness": {
            "named_checks": _metric(checks),
            "folds_agree": _metric(folds),
            "grammar_violations": _metric(violations),
            "negative_controls": _metric(controls),
        },
        "completeness": {
            "transitions_exercised": _metric(unexercised),
            "predicates_standing": _metric(silent),
            "carriers_filed": _metric(unaccounted),
        },
    }
    unmet = [
        f"{family}.{name}" for family, metrics in families.items()
        for name, metric in metrics.items() if not metric["met"]
    ]
    return {
        "build_id": build["build_id"],
        "table_digest": table["table_digest"],
        "families": families,
        "checks": individual,
        "absent_carriers": absent,
        "unmet_metrics": unmet,
        "verdict": "SATISFIED" if not unmet else "UNMET",
    }
