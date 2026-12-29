"""Tests for failure specimen F-03 (transcription inside a signed
statement). Each test is one claim of the lesson, run as an
experiment: the transcribed statement signs and verifies while
being wrong, the form check finds the malformed field without
knowing the right value, derivation finds a wrong value of the
right length, and the remediation refuses to sign what is
malformed."""
import unittest

from statement_builder import (SUCCESSOR_PUBKEY_HEX, V2_HASH_FIELDS,
                               V3_HASH_FIELDS, MalformedStatement,
                               build_by_derivation, build_by_transcription,
                               check_against_record, derive_successor_hash,
                               malformed_fields, sign, verify)

FIELD = "successor.pubkey_sha256"
OTHERS = {k: v for k, v in V3_HASH_FIELDS.items() if k != FIELD}


class RecordTest(unittest.TestCase):
    """The public-record values are what the lesson says they are."""

    def test_v2_carries_a_63_character_hash(self):
        self.assertEqual(len(V2_HASH_FIELDS[FIELD]), 63)
        self.assertEqual(len(V3_HASH_FIELDS[FIELD]), 64)

    def test_the_published_key_hashes_to_the_v3_value(self):
        self.assertEqual(len(bytes.fromhex(SUCCESSOR_PUBKEY_HEX)), 32)
        self.assertEqual(derive_successor_hash(), V3_HASH_FIELDS[FIELD])

    def test_v2_is_the_true_hash_with_one_a_missing(self):
        good, bad = V3_HASH_FIELDS[FIELD], V2_HASH_FIELDS[FIELD]
        self.assertEqual(bad[:32], good[:32])
        self.assertEqual(good[32], "a")
        self.assertEqual(bad[32:], good[33:])


class FailureTest(unittest.TestCase):
    def setUp(self):
        good = derive_successor_hash()
        # The literal as typed: split in two, one character lost at the split.
        self.signed = build_by_transcription(good[:32], good[33:], OTHERS)

    def test_the_transcribed_statement_reproduces_v2(self):
        self.assertEqual(self.signed["statement"][FIELD], V2_HASH_FIELDS[FIELD])

    def test_it_signs_and_verifies(self):
        self.assertTrue(verify(self.signed["statement"], self.signed["signature"]))

    def test_and_it_is_wrong(self):
        self.assertEqual(check_against_record(self.signed["statement"]), "DEPARTS_FROM_RECORD")

    def test_the_signature_binds_bytes_not_truth(self):
        # Repairing the field in place breaks the signature.
        repaired = dict(self.signed["statement"])
        repaired[FIELD] = derive_successor_hash()
        self.assertFalse(verify(repaired, self.signed["signature"]))


class DetectionTest(unittest.TestCase):
    def test_form_check_names_the_one_malformed_field_in_v2(self):
        self.assertEqual(malformed_fields(V2_HASH_FIELDS), [FIELD])

    def test_form_check_passes_v3(self):
        self.assertEqual(malformed_fields(V3_HASH_FIELDS), [])

    def test_form_check_needs_no_knowledge_of_the_right_value(self):
        for bad in ("f" * 63, "f" * 65, "F" * 64, "g" * 64, "", None, 7):
            self.assertEqual(malformed_fields({FIELD: bad}), [FIELD])

    def test_a_same_length_transcription_passes_the_form_check(self):
        good = derive_successor_hash()
        swapped = good[:10] + ("0" if good[10] != "0" else "1") + good[11:]
        statement = dict(OTHERS, **{FIELD: swapped})
        self.assertEqual(malformed_fields(statement), [])
        self.assertTrue(verify(statement, sign(statement)))

    def test_only_derivation_catches_it(self):
        good = derive_successor_hash()
        swapped = good[:10] + ("0" if good[10] != "0" else "1") + good[11:]
        self.assertEqual(check_against_record(dict(OTHERS, **{FIELD: swapped})), "DEPARTS_FROM_RECORD")
        self.assertEqual(check_against_record(dict(OTHERS, **{FIELD: good})), "MATCHES_RECORD")


class RemediationTest(unittest.TestCase):
    def test_the_derived_statement_matches_v3_and_verifies(self):
        signed = build_by_derivation(OTHERS)
        self.assertEqual(signed["statement"], V3_HASH_FIELDS)
        self.assertEqual(malformed_fields(signed["statement"]), [])
        self.assertTrue(verify(signed["statement"], signed["signature"]))
        self.assertEqual(check_against_record(signed["statement"]), "MATCHES_RECORD")

    def test_a_malformed_field_is_refused_before_signing(self):
        bad_others = dict(OTHERS, **{"previous.file_sha256": OTHERS["previous.file_sha256"][:-1]})
        with self.assertRaises(MalformedStatement) as caught:
            build_by_derivation(bad_others)
        self.assertIn("previous.file_sha256", str(caught.exception))

    def test_the_old_statement_is_left_as_filed(self):
        # The correction is a new statement; the old one still verifies.
        good = derive_successor_hash()
        old = build_by_transcription(good[:32], good[33:], OTHERS)
        new = build_by_derivation(OTHERS)
        self.assertTrue(verify(old["statement"], old["signature"]))
        self.assertNotEqual(old["signature"], new["signature"])


if __name__ == "__main__":
    unittest.main()
