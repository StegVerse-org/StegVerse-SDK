"""Failure specimen F-02: the placeholder that passed.

A segment close carries a manifest_sha256 field: the SHA-256 of
the segment's manifest. A SHA-256 has a form - exactly 64
lowercase hexadecimal characters. The historical specimen
(anchor chain entry 333, 2026-12-24) was issued with the field
carrying the literal text "e37f676bPLACEHOLDER"; every check
that existed passed it, because replay verifies linkage, not
the form of the fields inside an entry.

This module carries the three acts of the lesson:

- form_ok(value): the reader-side detection. A pure predicate
  over the value as filed; anyone can run it over any record.
- UnguardedWriter: the writer as it stood - issues any close it
  is handed. It reproduces the failure.
- GuardedWriter: the remediation as it stands on the record
  (cure round 3, wave B) - a close whose manifest field fails
  the form is refused, and the refusal is itself receipted in
  the writer's refusal log, so the record shows the attempts
  and their dispositions.

The correction half of the remediation - a later entry binding
the true hash while the defective entry stands - is the record
form taught by the lesson; here it is represented by
correction_for(), which names the true hash a correction entry
must carry for a defective close.
"""
import re

FORM = re.compile(r"^[0-9a-f]{64}$")

# The filed specimen, verbatim from anchor chain entry 333.
SPECIMEN_PLACEHOLDER = "e37f676bPLACEHOLDER"
# The true manifest hash, bound by the correction at entry 334.
SPECIMEN_TRUE_HASH = (
    "e37f676bd7f079e9137e41b93aade90a588bad620ed8adf88b4c4c"
    "1902da9a60")


def form_ok(value):
    """True iff value is exactly 64 lowercase hex characters."""
    return isinstance(value, str) and bool(FORM.match(value))


def form_failure_reason(value):
    """Why a value fails the form, in the lesson's two reasons:
    wrong length, or a character outside 0-9 a-f. Length is
    named first when both fail, matching the exhibit's order of
    inspection (count, then characters)."""
    if not isinstance(value, str) or len(value) != 64:
        return "wrong length: %d characters, not 64" % (
            len(value) if isinstance(value, str) else -1)
    bad = sorted({c for c in value if c not in "0123456789abcdef"})
    return "characters outside 0-9 a-f: %s" % "".join(bad)


def reader_check(closes):
    """The detection, run reader-side over a set of closes:
    returns [(close, reason)] for every close whose manifest
    field fails the form. Needs no writer's cooperation."""
    return [(c, form_failure_reason(c["manifest_sha256"]))
            for c in closes if not form_ok(c["manifest_sha256"])]


class UnguardedWriter:
    """The writer as it stood: issues what it is handed."""

    def __init__(self):
        self.issued = []

    def issue(self, close):
        self.issued.append(close)
        return {"issued": True, "close": close}


class GuardedWriter:
    """The writer as remediated: a close whose manifest field
    fails the form is refused, and the refusal is receipted."""

    def __init__(self):
        self.issued = []
        self.refusals = []

    def issue(self, close):
        if not form_ok(close["manifest_sha256"]):
            receipt = {
                "refused": True,
                "segment_id": close.get("segment_id"),
                "manifest_sha256": close["manifest_sha256"],
                "failed_predicate": "SEGMENT_MANIFEST_SHA256_MALFORMED",
                "reason": form_failure_reason(
                    close["manifest_sha256"]),
            }
            self.refusals.append(receipt)
            return receipt
        self.issued.append(close)
        return {"issued": True, "close": close}


def correction_for(close):
    """The correction entry's binding for the specimen close:
    the true hash the correction at anchor chain 334 carries.
    The defective entry stands; the correction names it and
    binds the true value beside it."""
    if close["manifest_sha256"] == SPECIMEN_PLACEHOLDER:
        return {"corrects_manifest_sha256": SPECIMEN_PLACEHOLDER,
                "true_manifest_sha256": SPECIMEN_TRUE_HASH}
    return None
