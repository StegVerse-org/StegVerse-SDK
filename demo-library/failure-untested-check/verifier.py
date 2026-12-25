"""Failure specimen F-37: the check that has never refused.

A verifier's verdict means exactly what its check list says —
no more. The historical specimen (assessment round 3, finding
R3-02, with ChatGPT's verifier_coverage) was the published
recheck verifier: it replayed the Base endpoint chain's middle
and checked the links, but it was blind to the chain's genesis
termination and to its entry count, and its file mode could
exit 0 over gaps. A shortened chain, a re-based chain, a copy
with pieces missing — each could pass, because the verifier
had never been built to refuse them.

This module carries the lesson's miniature and its two
verifiers:

- A six-entry chain under the rule: each entry's hash is the
  SHA-256 of the previous entry's hash, a newline, and the
  entry's text, starting from a genesis link of 64 zeros. The
  record states its count and its terminal anchor.
- verifier_middle: checks links only. It is not broken; it
  does exactly what its list says, and its PASS over a
  truncated or re-based record is a true statement about the
  middle.
- verifier_ends: the wave C form in miniature — links, plus
  genesis termination, plus count, plus head, all inside the
  verdict.
- NEGATIVES: the doctored variants as data, each with the
  verdict each verifier owes it and the reason the refusal
  must name. The cure on the record was proved the same way:
  eight doctored inputs, each refused with exit 1 for its
  intended reason, while the genuine runs exit 0.
"""
import copy
import hashlib

GENESIS = "0" * 64

TEXTS = [
    "the record opens",
    "a crossing is proposed",
    "the crossing is allowed",
    "a receipt is issued",
    "the receipt is anchored",
    "the record closes",
]

ALTERED_TEXT = "a receipt is issued twice"


def entry_hash(prev, text):
    """The chain rule: SHA-256 of prev, a newline, and text."""
    return hashlib.sha256((prev + "\n" + text).encode("utf-8")).hexdigest()


def build_chain(texts):
    """Build the entries for texts, from the genesis link."""
    entries = []
    prev = GENESIS
    for text in texts:
        digest = entry_hash(prev, text)
        entries.append({"prev": prev, "text": text, "hash": digest})
        prev = digest
    return entries


def make_record(entries):
    """A record: its entries, its stated count, its stated
    terminal anchor (the last entry's hash)."""
    return {"count": len(entries),
            "anchor": entries[-1]["hash"] if entries else None,
            "entries": entries}


def genuine_record():
    """The record as filed: six entries, count 6, anchor the
    sixth hash (6594b118...)."""
    return make_record(build_chain(TEXTS))


# --- The doctored variants (the record's statements are left
# unchanged in each: the copies lie about their contents, not
# about what they claim to be). ---

def truncate_last(record):
    """Variant 1: the last entry is removed."""
    r = copy.deepcopy(record)
    r["entries"] = r["entries"][:-1]
    return r


def drop_genesis(record):
    """Variant 2: the first entry is removed."""
    r = copy.deepcopy(record)
    r["entries"] = r["entries"][1:]
    return r


def alter_text(record):
    """Variant 3: entry 4's text is altered; every stated hash
    is left as filed."""
    r = copy.deepcopy(record)
    r["entries"][3]["text"] = ALTERED_TEXT
    return r


TRANSFORMS = {
    "truncate_last": truncate_last,
    "drop_genesis": drop_genesis,
    "alter_text": alter_text,
}


# --- The two verifiers. Each returns (passed, reason); a
# refusal names the check that fired. ---

def _links_verdict(entries):
    """The link check both verifiers share: every entry's
    stated hash recomputes from the previous entry's stated
    hash and its text. The first entry's own hash is taken as
    given — a links-only check has nothing before it to
    recompute from."""
    for i in range(1, len(entries)):
        if entry_hash(entries[i - 1]["hash"], entries[i]["text"]) != entries[i]["hash"]:
            return False, ("link break at entry %d: stated hash does not "
                           "recompute from the previous hash and the "
                           "entry's text" % (i + 1))
    return True, "links recompute"


def verifier_middle(record):
    """Verifier M: links only. Never counts, never looks at
    either end."""
    entries = record["entries"]
    if not entries:
        return False, "empty record: no links to check"
    ok, reason = _links_verdict(entries)
    return (True, "PASS: links recompute") if ok else (False, reason)


def verifier_ends(record):
    """Verifier E: the ends inside the verdict — genesis
    termination, links, count, head, in that order."""
    entries = record["entries"]
    if not entries:
        return False, ("genesis termination: no entries; the chain "
                       "does not terminate at genesis")
    first = entries[0]
    if first["prev"] != GENESIS:
        return False, ("genesis termination: the first entry's previous "
                       "link is not the genesis link of 64 zeros")
    if entry_hash(GENESIS, first["text"]) != first["hash"]:
        return False, ("genesis termination: the first entry does not "
                       "recompute from the genesis link")
    ok, reason = _links_verdict(entries)
    if not ok:
        return False, reason
    if len(entries) != record["count"]:
        return False, ("count: %d entries against a stated %d"
                       % (len(entries), record["count"]))
    if entries[-1]["hash"] != record["anchor"]:
        return False, "head: the last entry's hash is not the stated anchor"
    return True, "PASS: genesis, links, count, and head"


# --- The negative suite as data: each variant, the verdict
# each verifier owes it, and the reason the refusal must name.
# A refusal that fires on the wrong defect proves nothing
# about the one planted. ---

NEGATIVES = [
    {"name": "truncate_last",
     "transform": "truncate_last",
     "middle_passes": True,
     "ends_passes": False,
     "ends_reason": "count"},
    {"name": "drop_genesis",
     "transform": "drop_genesis",
     "middle_passes": True,
     "ends_passes": False,
     "ends_reason": "genesis termination"},
    {"name": "alter_text",
     "transform": "alter_text",
     "middle_passes": False,
     "middle_reason": "link break",
     "ends_passes": False,
     "ends_reason": "link break"},
]
