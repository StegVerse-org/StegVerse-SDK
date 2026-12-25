"""The data under check, for failure specimen F-29.

The contributor's changelog entry, in the form a governed act
deliberately used: two fields, rule and date. Its hash is the
SHA-256 of its text. This module is the data of record for the
specimen: the checker amendment (rule v1 -> v2) must leave
every byte of it unchanged, and the test suite proves that by
hashing this file before and after the amendment is applied.

The entry text and hash are the same miniature the StegLearn
lesson F-29 exhibits (steglearn.stegverse.org, Failure Series).
"""
import hashlib

# The contributor's changelog entry, as filed.
ENTRY_TEXT = ("rule=every rule change is carried into the chain "
              "as a changelog receipt; date=2026-12-09")

# The SHA-256 of ENTRY_TEXT, as printed in the lesson exhibit.
ENTRY_HASH = ("912d4b204352bf39d013af045a0c30aeeda65d32c3f0811704647"
              "12364d54f6e")


def entry():
    """The contributor's entry: text plus its stated hash."""
    return {"text": ENTRY_TEXT, "hash": ENTRY_HASH}


def wrong_hash_entry():
    """A genuinely malformed entry: the stated hash does not
    recompute from the text. Refused under any rule version."""
    return {"text": ENTRY_TEXT, "hash": "0" * 64}


def tampered_entry():
    """The contributor's text with one character changed,
    still carrying the original hash: the hash no longer
    recomputes. Refused under any rule version."""
    text = ENTRY_TEXT.replace("chain", "chair", 1)
    assert text != ENTRY_TEXT and len(text) == len(ENTRY_TEXT)
    return {"text": text, "hash": ENTRY_HASH}


def missing_field_entry():
    """An entry whose hash recomputes but which lacks the date
    field: well-hashed and still not well-formed, under v1 and
    v2 alike. Amending the form is not loosening it."""
    text = ("rule=every rule change is carried into the chain "
            "as a changelog receipt")
    return {"text": text,
            "hash": hashlib.sha256(text.encode("utf-8")).hexdigest()}
