import copy
import hashlib
import json
from pathlib import Path

from stegverse.deterministic_audit import (
    CLAIM_CLASSES,
    RULE_SET_VERSION,
    canonical_bytes,
    determine,
    record_paid_determination,
    verify_published_run,
)


ROOT = Path(__file__).resolve().parents[1]
PUBLIC_RUN = ROOT / "evidence" / "deterministic-audit" / "public-run.json"
RULES = [
    "sequence_contiguous",
    "predecessor_matches",
    "causal_chain_linear",
]


def _entry(body):
    entry = dict(body)
    entry["hash"] = hashlib.sha256(canonical_bytes(entry)).hexdigest()
    return entry


def _record(kind):
    if kind == "state_transition_log":
        schema = "stegverse.record.state-transition-log.v1"
        previous = "prev"
        bodies = [
            {"seq": 1, "prev": "GENESIS",
             "payload": {"transition_id": "T-1", "prior_state_ref": "STATE-0",
                         "new_state_ref": "STATE-1"}},
            {"seq": 2, "prev": None,
             "payload": {"transition_id": "T-2", "prior_state_ref": "STATE-1",
                         "new_state_ref": "STATE-2"}},
        ]
        invariants = RULES + ["transition_state_continues"]
    else:
        schema = ("stegverse.record.ledger.v1" if kind == "ledger"
                  else "stegverse.record.hash-chain.v1")
        previous = "prev_hash"
        bodies = [
            {"seq": 1, "prev_hash": "GENESIS", "kind": "receipt",
             "side": "assistant", "act_id": "AUDIT-1"},
            {"seq": 2, "prev_hash": None, "kind": "receipt",
             "side": "member", "act_id": "AUDIT-1"},
        ]
        if kind == "hash_chain":
            for body in bodies:
                body.pop("kind")
                body.pop("side")
                body["payload"] = {"record": "specimen", "crossing": body["seq"]}
        invariants = RULES
    entries = []
    for body in bodies:
        body[previous] = entries[-1]["hash"] if entries else "GENESIS"
        entries.append(_entry(body))
    return {
        "kind": kind,
        "schema": schema,
        "rule_set": {"version": RULE_SET_VERSION, "invariants": invariants},
        "entries": entries,
        "head": entries[-1]["hash"],
    }


def test_hash_chain_replay_determinism():
    assert determine(_record("hash_chain"))["results"]["replay_determinism"]["status"] == "PASS"


def test_hash_chain_invariant_preservation():
    assert determine(_record("hash_chain"))["results"]["invariant_preservation"]["status"] == "PASS"


def test_hash_chain_schema_adherence():
    assert determine(_record("hash_chain"))["results"]["schema_adherence"]["status"] == "PASS"


def test_hash_chain_causal_chain_integrity():
    assert determine(_record("hash_chain"))["results"]["causal_chain_integrity"]["status"] == "PASS"


def test_ledger_replay_determinism():
    assert determine(_record("ledger"))["results"]["replay_determinism"]["status"] == "PASS"


def test_ledger_invariant_preservation():
    assert determine(_record("ledger"))["results"]["invariant_preservation"]["status"] == "PASS"


def test_ledger_schema_adherence():
    assert determine(_record("ledger"))["results"]["schema_adherence"]["status"] == "PASS"


def test_ledger_causal_chain_integrity():
    assert determine(_record("ledger"))["results"]["causal_chain_integrity"]["status"] == "PASS"


def test_state_transition_log_replay_determinism():
    assert determine(_record("state_transition_log"))["results"]["replay_determinism"]["status"] == "PASS"


def test_state_transition_log_invariant_preservation():
    assert determine(_record("state_transition_log"))["results"]["invariant_preservation"]["status"] == "PASS"


def test_state_transition_log_schema_adherence():
    assert determine(_record("state_transition_log"))["results"]["schema_adherence"]["status"] == "PASS"


def test_state_transition_log_causal_chain_integrity():
    assert determine(_record("state_transition_log"))["results"]["causal_chain_integrity"]["status"] == "PASS"


def test_tampered_entry_names_the_altered_crossing():
    record = _record("ledger")
    record["entries"][1]["act_id"] = "TAMPERED"
    result = determine(record)
    assert result["results"]["replay_determinism"] == {
        "status": "FAIL",
        "failure_code": "REPLAY_HASH_MISMATCH_AT_2",
        "failure_at": 2,
    }
    assert result["determination"] == "FAIL"


def test_broken_causal_link_is_named_at_its_entry():
    record = _record("hash_chain")
    entry = record["entries"][1]
    entry["causal_links"] = ["f" * 64]
    entry["hash"] = hashlib.sha256(
        canonical_bytes({key: value for key, value in entry.items() if key != "hash"})
    ).hexdigest()
    record["head"] = entry["hash"]
    result = determine(record)
    assert result["results"]["replay_determinism"]["status"] == "PASS"
    assert result["results"]["causal_chain_integrity"]["failure_code"] == (
        "CAUSAL_LINK_UNRESOLVED_OR_REASSOCIATED_AT_2"
    )


def test_causal_predecessor_is_checked_even_when_rule_set_omits_it():
    record = _record("hash_chain")
    record["rule_set"]["invariants"] = ["sequence_contiguous"]
    entry = record["entries"][1]
    entry["prev_hash"] = "f" * 64
    entry["hash"] = hashlib.sha256(
        canonical_bytes({key: value for key, value in entry.items() if key != "hash"})
    ).hexdigest()
    record["head"] = entry["hash"]
    result = determine(record)
    assert result["results"]["invariant_preservation"]["status"] == "PASS"
    assert result["results"]["causal_chain_integrity"]["failure_code"] == (
        "CAUSAL_PREDECESSOR_MISMATCH_AT_2"
    )


def test_schema_violating_entry_is_named_at_its_entry():
    record = _record("ledger")
    entry = record["entries"][1]
    entry.pop("side")
    entry["hash"] = hashlib.sha256(
        canonical_bytes({key: value for key, value in entry.items() if key != "hash"})
    ).hexdigest()
    record["head"] = entry["hash"]
    result = determine(record)
    assert result["results"]["replay_determinism"]["status"] == "PASS"
    assert result["results"]["schema_adherence"]["failure_code"] == (
        "SCHEMA_REQUIRED_FIELD_MISSING_AT_2"
    )
    assert result["results"]["schema_adherence"]["failure_at"] == 2


def test_transition_state_invariant_fails_at_discontinuity():
    record = _record("state_transition_log")
    entry = record["entries"][1]
    entry["payload"]["prior_state_ref"] = "UNRELATED-STATE"
    entry["hash"] = hashlib.sha256(
        canonical_bytes({key: value for key, value in entry.items() if key != "hash"})
    ).hexdigest()
    record["head"] = entry["hash"]
    result = determine(record)
    assert result["results"]["invariant_preservation"]["failure_code"] == (
        "INVARIANT_STATE_DISCONTINUITY_AT_2"
    )


def test_uncarried_kind_is_explicitly_not_allow():
    result = determine({"kind": "unregistered_record"})
    assert result["determination"] == "NOT_ALLOW"
    assert all(result["results"][claim]["status"] == "NOT_ALLOW"
               for claim in CLAIM_CLASSES)
    assert result["failure_code"] == "NOT_CARRIED_KIND"


def test_noncanonical_input_fails_schema_adherence():
    record = _record("hash_chain")
    record["noncanonical_number"] = float("nan")
    result = determine(record)
    assert result["determination"] == "FAIL"
    assert result["input_digest"] is None
    assert result["results"]["schema_adherence"]["failure_code"] == (
        "RECORD_CANONICALIZATION_FAILED"
    )


def test_settlement_verification_failure_is_named_and_not_crossed(tmp_path):
    result = record_paid_determination(
        _record("ledger"),
        chain_path=tmp_path / "crossings.jsonl",
        payment_receipt_ref="rail-receipt-1",
        settlement_verifier=lambda payment: False,
    )
    assert result["paid_act"]["disposition"] == "SETTLEMENT_VERIFICATION_FAILED"
    assert not (tmp_path / "crossings.jsonl").exists()


def test_verified_settlement_uses_existing_paired_crossing_form(tmp_path):
    result = record_paid_determination(
        _record("ledger"),
        chain_path=tmp_path / "crossings.jsonl",
        payment_receipt_ref="rail-receipt-2",
        settlement_verifier=lambda payment: (
            payment == {
                "receipt_ref": "rail-receipt-2",
                "amount": "0.015",
                "currency": "USDT",
            }
        ),
    )
    assert result["paid_act"]["disposition"] == "SETTLEMENT_VERIFIED_AND_BOUND"
    assert result["paid_act"]["crossing"]["payment"]["state"] == "BOUND"
    chain = [json.loads(line) for line in (tmp_path / "crossings.jsonl").read_text().splitlines()]
    assert [entry["side"] for entry in chain] == ["origin", "destination"]
    assert chain[0]["payment"]["receipt_ref"] == "rail-receipt-2"


def test_published_public_run_replays_from_its_included_record():
    bundle = json.loads(PUBLIC_RUN.read_text(encoding="utf-8"))
    result = verify_published_run(bundle)
    assert result["matches"] is True
    assert result["run"] == bundle["run"]


def test_published_run_tampering_is_detected():
    bundle = json.loads(PUBLIC_RUN.read_text(encoding="utf-8"))
    tampered = copy.deepcopy(bundle)
    tampered["run"]["results"]["schema_adherence"]["status"] = "FAIL"
    result = verify_published_run(tampered)
    assert result["matches"] is False
    assert result["failure_code"] == "PUBLISHED_DETERMINATION_MISMATCH"
