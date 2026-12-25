"""Failure specimen F-33: the field the builder dropped.

A segment close carries a required set of fields: the segment
it seals, its span, its head, and manifest_sha256, the SHA-256
of the segment's manifest - the field a reader checks the
segment against. The historical specimen (anchor chain entry
324, 2026-12-24) was issued without its manifest field at all:
the payload builder that assembled the close dropped
manifest_sha256, so the close stood with nothing for a reader
to check the segment against. Every field present was
well-formed. The following entry (AC 325, "PQ MANIFEST
BINDING") supplied the binding; the close was never edited.

This module carries the acts of the lesson:

- completeness_check(close): the reader-side detection. Names
  every required field absent from the close. It is the prior
  predicate: presence first, form second.
- form_check(close): the F-02 detection, kept here to show
  its limit - it examines the fields that arrived, and over
  the dropped-field close it condemns nothing.
- reader_verdict(close): the two checks in the lesson's
  order, completeness first.
- BuggyBuilder: the builder as it stood - accepts the
  manifest hash as a separate argument and never merges it
  into the payload. It reproduces the failure.
- GuardedBuilder: the remediation as it stands on the
  record - a close missing any required field is refused,
  and the refusal is itself receipted.
- binding_entry(close, manifest_sha256): the AC 325 form -
  a following entry that supplies the binding the close
  lacks, naming the close it corrects. The close dict is
  not touched.
"""
import re

FORM = re.compile(r"^[0-9a-f]{64}$")

REQUIRED_FIELDS = ("segment_id", "span", "head_sha256",
                   "manifest_sha256")
HASH_FIELDS = ("head_sha256", "manifest_sha256")


def completeness_check(close):
    """The detection, run reader-side: returns the list of
    required fields absent from the close, in schema order.
    An empty list means the close is complete. Needs no
    builder's cooperation."""
    return [f for f in REQUIRED_FIELDS if f not in close]


def form_check(close):
    """The F-02 form check over the fields that arrived:
    returns [(field, value)] for every present hash field
    whose value is not 64 lowercase hex characters. Absent
    fields are not examined - which is exactly the limit
    this lesson exists to teach."""
    return [(f, close[f]) for f in HASH_FIELDS
            if f in close
            and not (isinstance(close[f], str)
                     and FORM.match(close[f]))]


def reader_verdict(close):
    """The two checks in the lesson's order. Returns
    (verdict, stage, detail): completeness condemns first,
    because a form check over present fields cannot see an
    absence."""
    missing = completeness_check(close)
    if missing:
        return ("FAIL", "completeness", missing)
    malformed = form_check(close)
    if malformed:
        return ("FAIL", "form", malformed)
    return ("PASS", None, [])


class BuggyBuilder:
    """The builder as it stood: the manifest hash is passed
    separately from the close's own fields, and the builder
    never merges it into the payload. The close it returns
    is missing manifest_sha256 - the AC 324 defect, in
    miniature."""

    def build(self, fields, manifest_sha256=None):
        close = dict(fields)
        # The defect: manifest_sha256 arrived as a separate
        # argument and is never written into the close.
        return close


class GuardedBuilder:
    """The builder as remediated: the separately passed
    manifest is merged in, and a close missing any required
    field is refused, with the refusal receipted."""

    def __init__(self):
        self.issued = []
        self.refusals = []

    def build(self, fields, manifest_sha256=None):
        close = dict(fields)
        if manifest_sha256 is not None:
            close["manifest_sha256"] = manifest_sha256
        missing = completeness_check(close)
        if missing:
            receipt = {
                "refused": True,
                "segment_id": close.get("segment_id"),
                "failed_predicate": "SEGMENT_CLOSE_INCOMPLETE",
                "missing_fields": missing,
            }
            self.refusals.append(receipt)
            return receipt
        self.issued.append(close)
        return {"issued": True, "close": close}


def binding_entry(close, manifest_sha256):
    """The AC 325 form: a following entry supplying the
    binding the close lacks. It names the close's segment
    and carries the manifest hash the DCAC twin carried.
    The close itself is not edited - this function reads
    it and returns a separate entry."""
    return {
        "kind": "PQ_MANIFEST_BINDING",
        "corrects_segment": close.get("segment_id"),
        "manifest_sha256": manifest_sha256,
    }
