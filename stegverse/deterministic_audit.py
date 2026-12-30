"""Public, deterministic replay and verification for carried records."""
from __future__ import annotations

import argparse
import hashlib
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Callable, Optional


RUN_SCHEMA = "stegverse.deterministic-audit.run.v1"
RECEIPT_SCHEMA = "stegverse.deterministic-audit.receipt.v1"
RULE_SET_VERSION = "stegverse.deterministic-audit.rules.v1"
PRICE = {"amount": "0.015", "currency": "USDT"}
CLAIM_CLASSES = (
    "replay_determinism",
    "invariant_preservation",
    "schema_adherence",
    "causal_chain_integrity",
)

RECORD_SCHEMAS = {
    "hash_chain": {
        "schema": "stegverse.record.hash-chain.v1",
        "sequence": "seq",
        "previous": "prev_hash",
        "required": ("seq", "prev_hash", "hash"),
    },
    "ledger": {
        "schema": "stegverse.record.ledger.v1",
        "sequence": "seq",
        "previous": "prev_hash",
        "required": ("seq", "prev_hash", "hash", "kind", "side"),
    },
    "state_transition_log": {
        "schema": "stegverse.record.state-transition-log.v1",
        "sequence": "seq",
        "previous": "prev",
        "required": ("seq", "prev", "payload", "hash"),
    },
}

SUPPORTED_INVARIANTS = {
    "sequence_contiguous",
    "predecessor_matches",
    "transition_state_continues",
    "causal_chain_linear",
}


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"),
        ensure_ascii=False, allow_nan=False,
    ).encode("utf-8")


def _digest(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def _result(passed: bool, failure_code: Optional[str] = None,
            failure_at: Optional[int] = None) -> dict[str, Any]:
    result = {"status": "PASS" if passed else "FAIL"}
    if failure_code:
        result["failure_code"] = failure_code
    if failure_at is not None:
        result["failure_at"] = failure_at
    return result


def _not_allowed(record: Any) -> dict[str, Any]:
    results = {
        claim: {"status": "NOT_ALLOW", "failure_code": "NOT_CARRIED_KIND"}
        for claim in CLAIM_CLASSES
    }
    record_kind = record.get("kind") if isinstance(record, Mapping) else None
    try:
        input_digest = _digest(record)
    except (TypeError, ValueError):
        input_digest = None
    return {
        "schema": RUN_SCHEMA,
        "record_kind": record_kind,
        "input_digest": input_digest,
        "rule_set_version": None,
        "results": results,
        "determination": "NOT_ALLOW",
        "failure_code": "NOT_CARRIED_KIND",
        "receipt_pair": _receipt_pair(input_digest, None, results, "NOT_ALLOW"),
    }


def _receipt_pair(input_digest: Optional[str], rule_set_version: Optional[str],
                  results: dict[str, Any], determination: str) -> dict[str, Any]:
    construction_body = {
        "schema": RECEIPT_SCHEMA,
        "side": "construction",
        "input_digest": input_digest,
        "rule_set_version": rule_set_version,
        "results": results,
        "determination": determination,
    }
    construction = {
        **construction_body,
        "receipt_sha256": _digest(construction_body),
    }
    verification_body = {
        "schema": RECEIPT_SCHEMA,
        "side": "verification",
        "input_digest": input_digest,
        "rule_set_version": rule_set_version,
        "determination": determination,
        "construction_receipt_sha256": construction["receipt_sha256"],
    }
    verification = {
        **verification_body,
        "receipt_sha256": _digest(verification_body),
    }
    return {"construction": construction, "verification": verification}


def _rule_set(record: Mapping[str, Any]) -> tuple[Optional[str], list[str], Optional[str]]:
    declared = record.get("rule_set")
    if not isinstance(declared, Mapping):
        return None, [], "RULE_SET_MISSING_OR_INVALID"
    version = declared.get("version")
    invariants = declared.get("invariants")
    if version != RULE_SET_VERSION:
        return str(version) if version is not None else None, [], "RULE_SET_VERSION_UNSUPPORTED"
    if (not isinstance(invariants, list)
            or any(not isinstance(item, str) or item not in SUPPORTED_INVARIANTS
                   for item in invariants)
            or len(set(invariants)) != len(invariants)):
        return RULE_SET_VERSION, [], "RULE_SET_INVARIANTS_INVALID"
    return RULE_SET_VERSION, invariants, None


def _schema_check(record: Mapping[str, Any], profile: Mapping[str, Any],
                  invariants: list[str], rule_error: Optional[str]) -> dict[str, Any]:
    try:
        canonical_bytes(record)
    except (TypeError, ValueError):
        return _result(False, "RECORD_CANONICALIZATION_FAILED")
    if record.get("schema") != profile["schema"]:
        return _result(False, "RECORD_SCHEMA_MISMATCH")
    entries = record.get("entries")
    if not isinstance(entries, list):
        return _result(False, "ENTRIES_NOT_A_LIST")
    if not isinstance(record.get("head"), str):
        return _result(False, "STATED_HEAD_MISSING_OR_INVALID")
    if rule_error:
        return _result(False, rule_error)
    if "transition_state_continues" in invariants and record.get("kind") != "state_transition_log":
        return _result(False, "TRANSITION_INVARIANT_NOT_VALID_FOR_KIND")
    required = profile["required"]
    for index, entry in enumerate(entries, 1):
        if not isinstance(entry, Mapping):
            return _result(False, f"ENTRY_NOT_AN_OBJECT_AT_{index}", index)
        missing = [field for field in required if field not in entry]
        if missing:
            return _result(False, f"SCHEMA_REQUIRED_FIELD_MISSING_AT_{index}", index)
        if not isinstance(entry.get(profile["sequence"]), int) or isinstance(
                entry.get(profile["sequence"]), bool):
            return _result(False, f"SCHEMA_SEQUENCE_INVALID_AT_{index}", index)
        if not isinstance(entry.get(profile["previous"]), str):
            return _result(False, f"SCHEMA_PREDECESSOR_INVALID_AT_{index}", index)
        if not isinstance(entry.get("hash"), str):
            return _result(False, f"SCHEMA_HASH_INVALID_AT_{index}", index)
        if record.get("kind") == "ledger" and (
                not isinstance(entry.get("kind"), str)
                or not isinstance(entry.get("side"), str)):
            return _result(False, f"SCHEMA_LEDGER_ENTRY_INVALID_AT_{index}", index)
        if record.get("kind") == "state_transition_log" and not isinstance(
                entry.get("payload"), Mapping):
            return _result(False, f"SCHEMA_TRANSITION_PAYLOAD_INVALID_AT_{index}", index)
        if record.get("kind") == "state_transition_log":
            payload = entry["payload"]
            if (not isinstance(payload.get("transition_id"), str)
                    or not payload["transition_id"]
                    or "prior_state_ref" not in payload
                    or (payload.get("prior_state_ref") is not None
                        and not isinstance(payload.get("prior_state_ref"), str))
                    or not isinstance(payload.get("new_state_ref"), str)):
                return _result(False, f"SCHEMA_TRANSITION_FIELDS_INVALID_AT_{index}", index)
        if not all(c in "0123456789abcdef" for c in entry["hash"]) or len(entry["hash"]) != 64:
            return _result(False, f"SCHEMA_HASH_FORMAT_INVALID_AT_{index}", index)
    head = record["head"]
    if head != "GENESIS" and (
            len(head) != 64 or any(c not in "0123456789abcdef" for c in head)):
        return _result(False, "STATED_HEAD_FORMAT_INVALID")
    return _result(True)


def _replay(record: Mapping[str, Any], profile: Mapping[str, Any]) -> dict[str, Any]:
    entries = record.get("entries")
    if not isinstance(entries, list):
        return _result(False, "REPLAY_ENTRIES_NOT_A_LIST")
    for index, entry in enumerate(entries, 1):
        if not isinstance(entry, Mapping):
            return _result(False, f"REPLAY_ENTRY_INVALID_AT_{index}", index)
        try:
            computed = _digest({key: value for key, value in entry.items() if key != "hash"})
        except (TypeError, ValueError):
            return _result(False, f"REPLAY_CANONICALIZATION_FAILED_AT_{index}", index)
        if computed != entry.get("hash"):
            return _result(False, f"REPLAY_HASH_MISMATCH_AT_{index}", index)
    calculated_head = entries[-1].get("hash") if entries else "GENESIS"
    if calculated_head != record.get("head"):
        return _result(False, "REPLAY_HEAD_MISMATCH")
    return _result(True)


def _invariants(record: Mapping[str, Any], profile: Mapping[str, Any],
                declared: list[str], rule_error: Optional[str]) -> dict[str, Any]:
    if rule_error:
        return _result(False, rule_error)
    entries = record.get("entries")
    if not isinstance(entries, list):
        return _result(False, "INVARIANT_ENTRIES_NOT_A_LIST")
    previous_name = profile["previous"]
    sequence_name = profile["sequence"]
    for index, entry in enumerate(entries, 1):
        if not isinstance(entry, Mapping):
            return _result(False, f"INVARIANT_ENTRY_INVALID_AT_{index}", index)
        if "sequence_contiguous" in declared and entry.get(sequence_name) != index:
            return _result(False, f"INVARIANT_SEQUENCE_GAP_AT_{index}", index)
        predecessor = entries[index - 2].get("hash") if index > 1 and isinstance(
            entries[index - 2], Mapping) else "GENESIS"
        if "predecessor_matches" in declared and entry.get(previous_name) != predecessor:
            return _result(False, f"INVARIANT_PREDECESSOR_MISMATCH_AT_{index}", index)
        if "transition_state_continues" in declared and index > 1:
            prior = entries[index - 2]
            prior_payload = prior.get("payload") if isinstance(prior, Mapping) else None
            payload = entry.get("payload")
            if (not isinstance(prior_payload, Mapping)
                    or not isinstance(payload, Mapping)
                    or payload.get("prior_state_ref") != prior_payload.get("new_state_ref")):
                return _result(False, f"INVARIANT_STATE_DISCONTINUITY_AT_{index}", index)
    return _result(True)


def _causal(record: Mapping[str, Any], profile: Mapping[str, Any]) -> dict[str, Any]:
    entries = record.get("entries")
    if not isinstance(entries, list):
        return _result(False, "CAUSAL_ENTRIES_NOT_A_LIST")
    previous_name = profile["previous"]
    sequence_name = profile["sequence"]
    for index, entry in enumerate(entries, 1):
        if not isinstance(entry, Mapping):
            return _result(False, f"CAUSAL_ENTRY_INVALID_AT_{index}", index)
        sequence = entry.get(sequence_name)
        if not isinstance(sequence, int) or isinstance(sequence, bool) or sequence != index:
            return _result(False, f"CAUSAL_SEQUENCE_GAP_AT_{index}", index)
        expected = "GENESIS" if index == 1 else (
            entries[index - 2].get("hash")
            if isinstance(entries[index - 2], Mapping) else None
        )
        if entry.get(previous_name) != expected:
            return _result(False, f"CAUSAL_PREDECESSOR_MISMATCH_AT_{index}", index)
        links = entry.get("causal_links")
        if links is not None and (
                not isinstance(links, list)
                or links != ([] if index == 1 else [expected])):
            return _result(False, f"CAUSAL_LINK_UNRESOLVED_OR_REASSOCIATED_AT_{index}", index)
    return _result(True)


def determine(record: Mapping[str, Any]) -> dict[str, Any]:
    """Recompute one supported record and return four independent determinations."""
    if not isinstance(record, Mapping) or record.get("kind") not in RECORD_SCHEMAS:
        return _not_allowed(record)

    profile = RECORD_SCHEMAS[record["kind"]]
    version, invariants, rule_error = _rule_set(record)
    results = {
        "replay_determinism": _replay(record, profile),
        "invariant_preservation": _invariants(record, profile, invariants, rule_error),
        "schema_adherence": _schema_check(record, profile, invariants, rule_error),
        "causal_chain_integrity": _causal(record, profile),
    }
    passed = all(result["status"] == "PASS" for result in results.values())
    determination = "ALLOW" if passed else "FAIL"
    try:
        input_digest = _digest(record)
    except (TypeError, ValueError):
        input_digest = None
    return {
        "schema": RUN_SCHEMA,
        "record_kind": record["kind"],
        "input_digest": input_digest,
        "rule_set_version": version,
        "results": results,
        "determination": determination,
        "receipt_pair": _receipt_pair(input_digest, version, results, determination),
    }


def verify_published_run(bundle: Mapping[str, Any]) -> dict[str, Any]:
    """Recompute a public bundle from its included record and compare its run."""
    if not isinstance(bundle, Mapping) or not isinstance(bundle.get("record"), Mapping):
        return {"matches": False, "failure_code": "PUBLISHED_RECORD_MISSING"}
    recomputed = determine(bundle["record"])
    matches = bundle.get("run") == recomputed
    return {
        "matches": matches,
        "determination": recomputed["determination"],
        "run": recomputed,
        **({} if matches else {"failure_code": "PUBLISHED_DETERMINATION_MISMATCH"}),
    }


def record_paid_determination(
    record: Mapping[str, Any],
    *,
    chain_path: str | Path,
    payment_receipt_ref: str,
    settlement_verifier: Callable[[Mapping[str, str]], bool],
) -> dict[str, Any]:
    """Verify an external settlement, then bind it through the existing crossing pair."""
    run = determine(record)
    payment = {
        "receipt_ref": payment_receipt_ref,
        **PRICE,
    }
    try:
        verified = (
            isinstance(payment_receipt_ref, str)
            and bool(payment_receipt_ref.strip())
            and settlement_verifier(dict(payment)) is True
        )
    except Exception:
        verified = False
    if not verified:
        return {
            "run": run,
            "paid_act": {
                "disposition": "SETTLEMENT_VERIFICATION_FAILED",
                "failure_code": "SETTLEMENT_VERIFICATION_FAILED",
                "payment": payment,
            },
        }
    try:
        from .chain_carry import record_crossing

        crossing = record_crossing(
            str(chain_path), "deterministic-audit-engine",
            "SUBMITTED_RECORD", "AUDIT_DETERMINATION", payment_receipt_ref,
        )
    except Exception:
        return {
            "run": run,
            "paid_act": {
                "disposition": "CROSSING_RECORDING_FAILED",
                "failure_code": "CROSSING_RECORDING_FAILED",
                "payment": payment,
            },
        }
    return {
        "run": run,
        "paid_act": {
            "disposition": "SETTLEMENT_VERIFIED_AND_BOUND",
            "payment": payment,
            "crossing": crossing,
        },
    }


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m stegverse.deterministic_audit")
    subparsers = parser.add_subparsers(dest="command", required=True)
    verify_parser = subparsers.add_parser("verify")
    verify_parser.add_argument("published_run")
    audit_parser = subparsers.add_parser("audit")
    audit_parser.add_argument("record")
    args = parser.parse_args(argv)
    if args.command == "verify":
        bundle = json.loads(Path(args.published_run).read_text(encoding="utf-8"))
        result = verify_published_run(bundle)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if result["matches"] else 1
    record = json.loads(Path(args.record).read_text(encoding="utf-8"))
    bundle = {"record": record, "run": determine(record)}
    print(json.dumps(bundle, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
