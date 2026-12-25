"""Failure specimen F-30: the entry a stranger cannot identify.

The early anchor entries (sequences 1-32) were written below
the detail standard: a digest and a few words each. The chain
replayed to MATCH - replay verifies that entries follow from
each other - but a reader who was not there could not say what
the entries bound, whose acts they were, or where the
referents stood to be checked. The detail standard is the one
Zhoran 'Kel's examination questions set: an entry must carry
enough detail for a stranger to identify what it binds.

This module carries the three acts of the lesson:

- stranger_test(entry): the detection. Answers, from the
  entry's own fields alone, the three identification
  questions - what it binds ("binds"), whose act it is
  ("recorded_by"), and where the referent stands
  ("referent"). A bare label does not count as a binding: it
  gestures at an event and names nothing.
- cure_entry(seq, detail): the remediation in its filed form
  (RECORD-SEARCHABILITY-CURES-001) - a new, additive entry
  that names the entry it cures and supplies the detail the
  original lacked. The original is never edited.
- fold(entries, cures): what a reader reads now - each
  original merged with the fields its cure supplies. Fields
  the original already carries are never overwritten by a
  cure, and the originals themselves are not mutated.

The miniature documents below are constructed for the
specimen; their digests are computed here, not transcribed,
so the binding in each miniature entry is real: the digest
verifies against its document while the entry still fails
the stranger test. Identification is a separate predicate
from linkage.
"""
import hashlib
import json

QUESTIONS = ("binds", "whose", "referent")

# The miniature bound documents. Constructed for the specimen.
DOCUMENTS = {
    1: "miniature document one: the genesis record of the "
       "example chain",
    2: "miniature document two: the example lane key "
       "designation",
    3: "miniature document three: the example segment manifest",
    4: "miniature document four: the example chain head "
       "attestation",
}


def digest_of(document):
    """The SHA-256 a binding carries, computed from the bound
    document itself."""
    return hashlib.sha256(document.encode("utf-8")).hexdigest()


def canonical_bytes(entry):
    return json.dumps(entry, sort_keys=True,
                      separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def entry_hash(entry):
    """The hash of an entry as filed, over its canonical
    bytes. Used to prove a cure leaves the original's bytes
    exactly as they stood."""
    return hashlib.sha256(canonical_bytes(entry)).hexdigest()


# The failure, reproduced: entries carrying a digest and a
# two-word label, and nothing else.
BELOW_STANDARD = [
    {"seq": 1, "digest": digest_of(DOCUMENTS[1]),
     "label": "weld placed"},
    {"seq": 2, "digest": digest_of(DOCUMENTS[2]),
     "label": "key named"},
    {"seq": 3, "digest": digest_of(DOCUMENTS[3]),
     "label": "close filed"},
]

# One entry written at the standard, for contrast: it passes
# the stranger test with no cure.
AT_STANDARD = {
    "seq": 4,
    "digest": digest_of(DOCUMENTS[4]),
    "binds": "the example chain head attestation",
    "recorded_by": "the example lane's writer",
    "referent": "the attestation stands in the example "
                "chain's published attestation file; verify "
                "its signature from that file",
    "governing_rule": "the example writer rule, version 1",
}


def stranger_test(entry):
    """The detection: which of the three identification
    questions the entry alone answers. Returns a dict keyed
    by question - "binds", "whose", "referent" - with True
    where the entry's own fields answer it."""
    return {
        "binds": bool(entry.get("binds")),
        "whose": bool(entry.get("recorded_by")),
        "referent": bool(entry.get("referent")),
    }


def identifiable(entry):
    """True iff the entry answers all three questions."""
    return all(stranger_test(entry).values())


# The detail each cure supplies, per cured sequence.
CURE_DETAILS = {
    1: {
        "binds": "the genesis record of the example chain",
        "recorded_by": "the example lane's writer, at the "
                       "chain's opening",
        "referent": "the genesis record stands as entry 1 of "
                    "the example chain; recompute it by "
                    "replay from the chain's published texts",
        "governing_rule": "the example writer rule, version 1",
    },
    2: {
        "binds": "the example lane's key designation",
        "recorded_by": "the example lane's writer",
        "referent": "the designation stands in the example "
                    "lane's published key record; recompute "
                    "its digest from that record",
        "governing_rule": "the example writer rule, version 1",
    },
    3: {
        "binds": "the example segment manifest",
        "recorded_by": "the example coordinator's writer",
        "referent": "the manifest stands in the example "
                    "segment's published manifest file; hash "
                    "it and compare",
        "governing_rule": "the example writer rule, version 1",
    },
}


def cure_entry(seq, detail):
    """A cure entry in the filed form: a separate, additive
    entry naming the sequence it cures and carrying the
    detail the original lacked."""
    cure = {"kind": "RECORD_SEARCHABILITY_CURE",
            "cures_seq": seq}
    cure.update(detail)
    return cure


def build_cures():
    """The cure program over the below-standard set, one cure
    entry per deficient original."""
    return [cure_entry(seq, CURE_DETAILS[seq])
            for seq in sorted(CURE_DETAILS)]


def fold(entries, cures):
    """The reader's view: each original merged with the
    fields its cure supplies. A cure fills only fields the
    original lacks; originals are copied, never mutated."""
    by_seq = {c["cures_seq"]: c for c in cures}
    folded = []
    for entry in entries:
        merged = dict(entry)
        cure = by_seq.get(entry.get("seq"))
        if cure:
            for field in ("binds", "recorded_by", "referent",
                          "governing_rule"):
                if field not in merged and field in cure:
                    merged[field] = cure[field]
        folded.append(merged)
    return folded
