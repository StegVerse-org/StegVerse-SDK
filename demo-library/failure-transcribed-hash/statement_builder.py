"""Failure specimen F-03: transcription inside a signed statement.

The failure, the detection and the remediation in miniature:

- build_by_transcription is the failure, reproduced: the successor
  hash is carried as a typed literal split in two, one character is
  lost at the split, and the statement is signed as it stands.
- malformed_fields is the first half of the detection: every hash
  field must be 64 lowercase hexadecimal characters.
- derive_successor_hash is the second half: the value is recomputed
  from the published key bytes, never carried as text. Only this
  half catches a transcription that keeps the length.
- build_by_derivation is the remediation: derive, assert the form,
  refuse to sign a malformed statement, and only then sign.

The hash fields and the successor public key below are the public
record: StegVerse head attestations v2 and v3 and the proof-of-
possession package, as published in StegVerse-Labs/Site under
recheck/heads and recheck/pq.

The signer here is a stand-in: a keyed hash over the canonical
statement, with a key that exists only in this file. It has the one
property the lesson needs, that a signature binds the signer to
exact bytes and to nothing else. The real attestations are signed
with Ed25519; this specimen holds no real key and verifies no real
signature. No network, no chain writes.
"""
import hashlib
import hmac
import json
import re

HEX64 = re.compile(r"^[0-9a-f]{64}$")
DEMO_KEY = b"failure-transcribed-hash demo key, not a real key"

SUCCESSOR_PUBKEY_HEX = (
    "13458a47ba177aca5cf8211d5c3f882897ffc297c18f1f9f471f657b02db33ad"
)

V2_HASH_FIELDS = {
    "heads.anchor_chain.head":
        "77dc67c7856d766faa51ac2cd8cd7a526d6eb224e18a4cbf92fa9ee9a52b68c2",
    "heads.dcac.head":
        "62f7fee8e4007f19d1dab9bc22fdcef0b475466b856ffdb7e48380fcad60366f",
    "previous.file_sha256":
        "5abd19d0586cc84cb042bae858af7e702a968fa61b4e93ef789af8cfbc8535bf",
    "successor.pubkey_sha256":
        "7c7c9733f516b760784fe208838a17eafd1dacd0549c3b7af17389000a0e818",
}

V3_HASH_FIELDS = {
    "heads.anchor_chain.head":
        "7eabfebef6d9998102156ca5dd6ffff1f9152052e986c035d66b1c1a7fac9603",
    "heads.dcac.head":
        "4e27f232abd4d8db60f76da66bdc1291701d435fb368aad024affd4cb4f75089",
    "previous.file_sha256":
        "fae2d3bc04042aa598f259168826fd0f2304764c4f57b2b577156bf8a5408356",
    "successor.pubkey_sha256":
        "7c7c9733f516b760784fe208838a17eaafd1dacd0549c3b7af17389000a0e818",
}


class MalformedStatement(ValueError):
    """Raised instead of signing a statement with a malformed field."""


def canonical(statement):
    return json.dumps(statement, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sign(statement):
    return hmac.new(DEMO_KEY, canonical(statement), hashlib.sha256).hexdigest()


def verify(statement, signature):
    """True when the signer signed exactly these bytes. Nothing more."""
    return hmac.compare_digest(sign(statement), signature)


def malformed_fields(hash_fields):
    """The names of the hash fields that are not 64 lowercase hex."""
    return [name for name, value in hash_fields.items()
            if not (isinstance(value, str) and HEX64.match(value))]


def derive_successor_hash(pubkey_hex=SUCCESSOR_PUBKEY_HEX):
    """The successor hash, recomputed from the published key bytes."""
    return hashlib.sha256(bytes.fromhex(pubkey_hex)).hexdigest()


def build_by_transcription(first_half, second_half, other_fields):
    """The failure: join a typed literal and sign whatever results."""
    statement = dict(other_fields)
    statement["successor.pubkey_sha256"] = first_half + second_half
    return {"statement": statement, "signature": sign(statement)}


def build_by_derivation(other_fields, pubkey_hex=SUCCESSOR_PUBKEY_HEX):
    """The remediation: derive, assert the form, then sign."""
    statement = dict(other_fields)
    statement["successor.pubkey_sha256"] = derive_successor_hash(pubkey_hex)
    bad = malformed_fields(statement)
    if bad:
        raise MalformedStatement("not signed; malformed: " + ", ".join(sorted(bad)))
    return {"statement": statement, "signature": sign(statement)}


def check_against_record(statement, pubkey_hex=SUCCESSOR_PUBKEY_HEX):
    """Compare what a statement says with what the record derives.

    Returns MATCHES_RECORD or DEPARTS_FROM_RECORD. This is the check
    that catches a transcription of the right length.
    """
    stated = statement.get("successor.pubkey_sha256")
    return "MATCHES_RECORD" if stated == derive_successor_hash(pubkey_hex) else "DEPARTS_FROM_RECORD"
