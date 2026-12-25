"""Failure specimen F-28: the probe admitted.

An anchor entry binds a digest: the SHA-256 of some content.
The null digest - 64 zero characters - is the value a writer
uses when there is nothing to write, and no content hashes to
it. The historical specimen (anchor chain entry 9,
2026-12-05T12:16:57Z) carried the null digest under the label
"route probe - invalid digest, must refuse", payment standing
NONE. The label said refuse; the door admitted it, because
fail-closed input validation did not yet stand. Entry 11
(2026-12-05T12:30:12Z) is the additive correction, from a
CC-A finding; entry 9 stands as filed.

This module carries the three acts of the lesson:

- census(entries): the reader-side detection. Scans a record
  for entries whose own terms condemn them - a null digest, a
  label carrying a probe marker or its own refusal
  instruction, an empty referent standing in a digest's
  place. Needs no writer's cooperation.
- UnvalidatedWriter: the door as it stood - admits what it is
  handed. It reproduces the failure.
- FailClosedWriter: the remediation's first half - a digest
  that is the null digest or is not 64 lowercase hex is
  refused, and the refusal is receipted, so the record shows
  the attempt and its disposition.

The remediation's second half - the additive correction, an
entry that names the defect while the defective entry stands
- is the record form taught by the lesson; here it is
represented by correction_for(), which names the correction
entry a census finding calls for.
"""
import re

FORM = re.compile(r"^[0-9a-f]{64}$")

NULL_DIGEST = "0" * 64
ABSENT_REFERENT = "ABSENT_NO_REFERENT"

# The filed specimens, verbatim from the anchor chain.
SPECIMEN_ENTRY_9 = {
    "digest": NULL_DIGEST,
    "label": "route probe - invalid digest, must refuse",
}
SPECIMEN_ENTRY_11 = {
    "digest": ("58177d9d787ff6c770f9905f3935862fe30788f570142aa268771"
               "f4979fd7d41"),
    "label": "additive correction to entry 9",
}

PROBE_MARKERS = ("probe", "must refuse")


def form_ok(value):
    """True iff value is exactly 64 lowercase hex characters.
    This is the F-02 predicate; F-28 exists because it is not
    sufficient - the null digest passes it."""
    return isinstance(value, str) and bool(FORM.match(value))


def is_null_digest(value):
    """True iff value is the null digest, the digest of
    nothing: 64 zero characters, which no content hashes to."""
    return value == NULL_DIGEST


def label_condemns(entry):
    """True iff the entry's own label carries a probe marker
    or its own refusal instruction."""
    label = str(entry.get("label", "")).lower()
    return any(marker in label for marker in PROBE_MARKERS)


def census(entries):
    """The detection, run reader-side over a set of entries:
    returns [(entry, reason)] for every entry whose own terms
    condemn it - null digest, empty referent standing as a
    digest, or a self-condemning label."""
    flagged = []
    for entry in entries:
        digest = entry.get("digest")
        if digest == ABSENT_REFERENT:
            flagged.append(
                (entry, "empty referent standing as a digest"))
        elif is_null_digest(digest):
            flagged.append((entry, "null digest: binds nothing"))
        elif label_condemns(entry):
            flagged.append(
                (entry, "label condemns the entry: probe marker "
                        "or its own refusal instruction"))
    return flagged


class UnvalidatedWriter:
    """The door as it stood on 2026-12-05: admits what it is
    handed, because nothing at the door tests what arrives."""

    def __init__(self):
        self.issued = []

    def issue(self, entry):
        self.issued.append(entry)
        return {"issued": True, "entry": entry}


class FailClosedWriter:
    """The door as remediated: a digest that is the null
    digest or fails the form is refused, and the refusal is
    receipted with its failed predicate named."""

    def __init__(self):
        self.issued = []
        self.refusals = []

    def issue(self, entry):
        digest = entry.get("digest")
        if is_null_digest(digest):
            return self._refuse(entry, "NULL_DIGEST",
                                "the null digest binds nothing")
        if not form_ok(digest):
            return self._refuse(
                entry, "DIGEST_MALFORMED",
                "not 64 lowercase hex characters")
        self.issued.append(entry)
        return {"issued": True, "entry": entry}

    def _refuse(self, entry, predicate, reason):
        receipt = {
            "refused": True,
            "digest": entry.get("digest"),
            "label": entry.get("label"),
            "failed_predicate": predicate,
            "reason": reason,
        }
        self.refusals.append(receipt)
        return receipt


def correction_for(entry):
    """The additive correction a census finding calls for: it
    names the condemned entry and the reason; the condemned
    entry itself stands, unedited."""
    for flagged, reason in census([entry]):
        return {"corrects": flagged, "reason": reason,
                "form": "additive correction entry; the "
                        "condemned entry stands as filed"}
    return None
