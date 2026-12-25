"""Failure specimen F-34: the well-formed wrong name.

A rail's record names the hostname at which the rail answers.
A hostname has a form - labels of letters, digits, and hyphens
separated by dots - but unlike a hash (F-02), a hostname also
claims a fact about the world: that the name resolves and a
face answers at it. The historical specimen (anchor chain
entry 300 and DCAC entry 9) named the BNB rail at
"bnbchain.stegverse.org": perfectly formed, plausible, and
backed by no DNS record at all. The rail answers at
"bnb.stegverse.org". Both chains replayed to MATCH; no form
check can see this failure, because the wrong name and the
right name have the same shape.

This module carries the acts of the lesson:

- form_ok(name): the form check. Necessary, and blind to this
  class by construction.
- Resolver: the world-side abstraction. resolve(name) returns
  the table entry for a name, or None when the name does not
  resolve. TableResolver is the offline implementation used
  here, standing in for a real DNS lookup; its table is the
  lesson's miniature of the live act.
- probe(resolver, name): the detection's second half - the
  name resolves AND a face answers at it.
- resolution_check(records, resolver): the detection, run
  reader-side over a record set; flags exactly the records
  whose names fail to resolve or fail to answer.
- correction_for(record): the remediation half - the
  correction binding (anchor chain 323 / DCAC 29) naming the
  answering name for the specimen record. The filed record is
  never edited; the correction is a separate binding that
  names the defect and the true name beside it.
"""
import re

# Hostname form: dot-separated labels, each 1-63 characters of
# letters, digits, and hyphens, not starting or ending with a
# hyphen; at least two labels; the final label all letters,
# length >= 2; total length <= 253.
_LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
FORM = re.compile(r"^(?:%s\.)+[A-Za-z]{2,63}$" % _LABEL)

# The filed specimen, verbatim from anchor chain 300 / DCAC 9.
SPECIMEN_WRONG_NAME = "bnbchain.stegverse.org"
# The answering name, bound by the correction at AC 323 /
# DCAC 29.
SPECIMEN_ANSWERING_NAME = "bnb.stegverse.org"

# The offline resolver table: the lesson's miniature of the
# live act (a real DNS lookup and a probe of the answering
# face). Names absent from the table do not resolve.
OFFLINE_TABLE = {
    "bnb.stegverse.org": {"answers": True},
    "steglearn.stegverse.org": {"answers": True},
}

# The record set of the lesson: the specimen record as filed,
# beside sound records.
SPECIMEN_RECORDS = [
    {"rail": "bnb", "answers_at": SPECIMEN_WRONG_NAME},
    {"rail": "bnb", "answers_at": SPECIMEN_ANSWERING_NAME},
    {"face": "steglearn", "answers_at": "steglearn.stegverse.org"},
]


def form_ok(name):
    """True iff name is a well-formed hostname. This check
    sees the field alone; it cannot see whether the name
    names anything."""
    return (isinstance(name, str) and len(name) <= 253
            and bool(FORM.match(name)))


class TableResolver:
    """A resolver over a fixed table, standing in for DNS.
    resolve(name) returns the entry dict, or None when the
    name does not resolve."""

    def __init__(self, table):
        self.table = dict(table)

    def resolve(self, name):
        return self.table.get(name)


def probe(resolver, name):
    """True iff the name resolves AND a face answers at it."""
    entry = resolver.resolve(name)
    return bool(entry) and bool(entry.get("answers"))


def resolution_failure_reason(resolver, name):
    """Why a name fails the resolution check: it does not
    resolve, or it resolves and nothing answers."""
    entry = resolver.resolve(name)
    if entry is None:
        return "does not resolve"
    if not entry.get("answers"):
        return "resolves, but nothing answers"
    return None


def resolution_check(records, resolver):
    """The detection, run reader-side over a set of records:
    returns [(record, reason)] for every record whose
    answers_at name fails the resolution check. Needs no
    writer's cooperation, but unlike the form check it asks
    the world (here, the resolver) rather than the field."""
    out = []
    for record in records:
        reason = resolution_failure_reason(
            resolver, record["answers_at"])
        if reason is not None:
            out.append((record, reason))
    return out


def correction_for(record):
    """The correction entry's binding for the specimen
    record: the answering name the corrections at anchor
    chain 323 and DCAC 29 carry. The defective record stands;
    the correction names it and binds the true name beside
    it. Returns None for a record that needs no correction."""
    if record.get("answers_at") == SPECIMEN_WRONG_NAME:
        return {"corrects_answers_at": SPECIMEN_WRONG_NAME,
                "true_answers_at": SPECIMEN_ANSWERING_NAME}
    return None
