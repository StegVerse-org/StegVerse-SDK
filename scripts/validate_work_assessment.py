#!/usr/bin/env python3
"""Validate work assessment determinations; name the form rule each defect breaks.

A determination with no HOSTED_LANE_REQUIRED part is valid: all-local is the preferred case.
Structural findings only: nothing is routed or performed, and nothing is authorized.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "schemas" / "stegverse.work-assessment-determination.v1.schema.json"
# Field of a hosted part -> the form rule a finding at or below it breaks.
HOSTED_PART_RULES = {
    "reason": "HOSTED_PART_NAMES_REASON",
    "budget_bound": "HOSTED_PART_CARRIES_BUDGET_BOUND",
    "return_specification": "HOSTED_PART_CARRIES_RETURN_SPECIFICATION",
}
SCHEMA_RULE = "ASSESSMENT_SCHEMA"


def _load_structural_validator():
    # SDK-native, stdlib-only validator, loaded by file so this check runs without
    # installing the package or any third-party dependency.
    path = ROOT / "stegverse" / "structural_validator_candidate.py"
    spec = importlib.util.spec_from_file_location("_stegverse_structural_validator", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


structural = _load_structural_validator()


def _rule(determination, path):
    segments = path.split("/")[1:]
    if len(segments) >= 3 and segments[0] == "parts":
        part = determination["parts"][int(segments[1])]
        if part.get("carrier_class") == "HOSTED_LANE_REQUIRED":
            return HOSTED_PART_RULES.get(segments[2], SCHEMA_RULE)
    return SCHEMA_RULE


def assess(determination):
    """ALLOW or DENY for one parsed determination."""
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    digest = hashlib.sha256(structural.canonical_bytes(schema)).hexdigest()
    result = structural.validate(determination, schema, digest)
    findings = [{**error, "rule": _rule(determination, error["path"])} for error in result["errors"]]
    return {
        "disposition": "ALLOW" if result["valid"] else "DENY",
        "failed_rules": sorted({finding["rule"] for finding in findings}),
        "findings": findings,
        "authority_effect": "NONE",
    }


def assess_file(path):
    try:
        determination = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError) as exc:
        return {"disposition": "FAIL_CLOSED", "failed_rules": ["DETERMINATION_READABLE_JSON"],
                "findings": [{"path": "", "code": type(exc).__name__, "rule": "DETERMINATION_READABLE_JSON"}],
                "authority_effect": "NONE"}
    return assess(determination)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("determinations", nargs="+", type=Path)
    results = [{"determination": str(path), **assess_file(path)} for path in parser.parse_args(argv).determinations]
    print(json.dumps(results, indent=2))
    return 0 if all(result["disposition"] == "ALLOW" for result in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
