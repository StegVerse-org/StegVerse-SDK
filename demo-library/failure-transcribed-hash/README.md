# Failure specimen F-03 — transcription inside a signed statement

Demo Library specimen for StegLearn's Failure Series
(Detection and Remediation), lesson F-03,
*Signed, Verified, and Wrong*
(steglearn.stegverse.org/failure-transcribed-hash).

The specimen of record: head attestation v2 (2026-12-24)
gives its successor key's hash with 63 characters. A SHA-256
hash in hexadecimal is always 64. One character was lost
where the program that built the statement carried the hash
as a hand-typed literal split in two. The statement was
signed, and its signature verifies: a signature binds the
signer to exact bytes and says nothing about whether they
are true. Attestation v3 (anchor chain 350) reads the hash
from the record, cross-checks it against the SHA-256 of the
published successor public key, and asserts the form of
every hash field before signing. The v2 statement stands as
filed.

This directory carries the experiment:

- `statement_builder.py` — the transcribing builder (the
  failure, reproduced), the form check and the derivation
  (the two halves of the detection), and the deriving builder
  that refuses to sign a malformed statement (the
  remediation). The hash fields and the successor public key
  are the public record, copied from StegVerse-Labs/Site
  `recheck/heads` and `recheck/pq`.
- `test_statement_builder.py` — the proof suite: the split
  literal reproduces the v2 value exactly; the statement
  signs, verifies, and departs from the record; repairing the
  field in place breaks the signature; the form check names
  the one malformed field in v2 and passes v3; a wrong value
  of the right length passes the form check and is caught
  only by derivation; the deriving builder reproduces the v3
  fields and refuses a malformed one before signing.
- `validate.sh` — runs the suite (the catalog step).

The signer is a stand-in: a keyed hash with a key that exists
only in this directory. The real attestations are signed with
Ed25519; this specimen holds no real key and verifies no real
signature.

No key material, no network, no chain writes.
