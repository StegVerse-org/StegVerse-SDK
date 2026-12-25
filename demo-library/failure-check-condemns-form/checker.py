"""Failure specimen F-29: the check that condemns the valid
form.

A verifier carries two kinds of predicates. The integrity
predicate asks whether the data is intact: an entry's hash is
the SHA-256 of its text, and must recompute. The form
predicate asks whether the entry is shaped as the governing
rule requires: the fields it names, in the order it names.

The historical specimen (PAIR-000144 on the 8374 endpoint
chain, diagnosed in CHAIN_GAP_DIAGNOSIS__01, 2026-12-13): the
pair carried two changelog well-formedness problems no cure
pair was permitted to divert, because the chain's content was
undamaged - every hash recomputed, the terminal anchor
matched - and the contributor stood behind his form. The
mismatch lived in the check's definition of well-formed. The
chain reached MATCH by a check-form amendment carried into
the chain as a RULE_CHANGE; the data was never edited.

This module carries that shape in miniature:

- data.py holds the contributor's entry (two fields) and
  malformed variants. It is never modified by the amendment.
- rule_v1.json is the check as it stood (three fields).
- rule_v2.json is the amendment (two fields), declaring the
  version it amends and that it is carried as a RULE_CHANGE.
- check(entry, rule) separates the two predicates, so a
  refusal names its kind: integrity, or form.
"""
import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
RULE_V1 = os.path.join(HERE, "rule_v1.json")
RULE_V2 = os.path.join(HERE, "rule_v2.json")


def load_rule(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_fields(text):
    """Parse 'key=value; key=value' into [(key, value), ...],
    or None if any field is not a key=value pair."""
    fields = []
    for part in text.split("; "):
        if "=" not in part:
            return None
        key, value = part.split("=", 1)
        fields.append((key, value))
    return fields


def hash_ok(entry):
    """The integrity predicate: the stated hash recomputes
    from the entry's text."""
    digest = hashlib.sha256(entry["text"].encode("utf-8")).hexdigest()
    return digest == entry["hash"]


def form_ok(entry, rule):
    """The form predicate, under one rule version: the entry's
    field names, in order, are exactly the rule's."""
    fields = parse_fields(entry["text"])
    if fields is None:
        return False
    return [k for k, _ in fields] == rule["field_order"]


def check(entry, rule):
    """Run both predicates, separately named. Returns
    (ok, reason): an integrity refusal is about the data; a
    form refusal is about the rule's definition, and may be
    the check's defect rather than the entry's."""
    if not hash_ok(entry):
        return False, "integrity: hash does not recompute"
    if not form_ok(entry, rule):
        fields = parse_fields(entry["text"])
        names = [k for k, _ in fields] if fields else None
        return False, ("form: fields %s do not match required %s "
                       "under rule version %s"
                       % (names, rule["field_order"], rule["version"]))
    return True, "ok"


def check_v1(entry):
    return check(entry, load_rule(RULE_V1))


def check_v2(entry):
    return check(entry, load_rule(RULE_V2))
