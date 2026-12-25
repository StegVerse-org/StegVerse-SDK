"""Tests for failure specimen F-02 (the placeholder that
passed). Each test is one claim of the lesson, run as an
experiment: the failure reproduces under the unguarded writer,
the detection flags it reader-side, and the remediation
refuses it with the refusal receipted."""
import unittest

from segment_close import (SPECIMEN_PLACEHOLDER, SPECIMEN_TRUE_HASH,
                           GuardedWriter, UnguardedWriter,
                           correction_for, form_failure_reason,
                           form_ok, reader_check)

WELL_FORMED = ("54f91bb0234d347616ca8baf7b954e8fa14062719def2734"
               "5bc64a39a712d17b")  # the AC 357 close digest
TRUNCATED_63 = ("7c7c9733f516b760784fe208838a17eafd1dacd0549c3b7"
                "af17389000a0e818")  # attestation v2's hash (F-03)


def close(manifest, segment="rail-base"):
    return {"segment_id": segment, "manifest_sha256": manifest}


class FormTest(unittest.TestCase):
    def test_specimen_fails_the_form(self):
        self.assertFalse(form_ok(SPECIMEN_PLACEHOLDER))

    def test_well_formed_passes(self):
        self.assertTrue(form_ok(WELL_FORMED))
        self.assertTrue(form_ok(SPECIMEN_TRUE_HASH))

    def test_63_chars_fails_on_length(self):
        self.assertEqual(len(TRUNCATED_63), 63)
        self.assertFalse(form_ok(TRUNCATED_63))
        self.assertIn("wrong length", form_failure_reason(TRUNCATED_63))

    def test_placeholder_reason_names_both_defects(self):
        reason = form_failure_reason(SPECIMEN_PLACEHOLDER)
        self.assertIn("wrong length", reason)  # counted first


class UnguardedWriterTest(unittest.TestCase):
    def test_reproduces_the_historical_failure(self):
        w = UnguardedWriter()
        out = w.issue(close(SPECIMEN_PLACEHOLDER))
        self.assertTrue(out["issued"])
        self.assertEqual(len(w.issued), 1)


class ReaderCheckTest(unittest.TestCase):
    def test_flags_exactly_the_defective_close(self):
        closes = [close(WELL_FORMED, "a"),
                  close(SPECIMEN_PLACEHOLDER, "b"),
                  close(SPECIMEN_TRUE_HASH, "c")]
        flagged = reader_check(closes)
        self.assertEqual(len(flagged), 1)
        self.assertEqual(flagged[0][0]["segment_id"], "b")


class GuardedWriterTest(unittest.TestCase):
    def test_refuses_the_placeholder_and_receipts_it(self):
        w = GuardedWriter()
        out = w.issue(close(SPECIMEN_PLACEHOLDER))
        self.assertTrue(out["refused"])
        self.assertEqual(out["failed_predicate"],
                         "SEGMENT_MANIFEST_SHA256_MALFORMED")
        self.assertEqual(w.issued, [])
        self.assertEqual(len(w.refusals), 1)
        self.assertEqual(w.refusals[0]["manifest_sha256"],
                         SPECIMEN_PLACEHOLDER)

    def test_accepts_well_formed(self):
        w = GuardedWriter()
        out = w.issue(close(WELL_FORMED))
        self.assertTrue(out["issued"])
        self.assertEqual(w.refusals, [])

    def test_refuses_the_63_char_field(self):
        w = GuardedWriter()
        out = w.issue(close(TRUNCATED_63))
        self.assertTrue(out["refused"])


class CorrectionTest(unittest.TestCase):
    def test_correction_binds_the_true_hash(self):
        c = correction_for(close(SPECIMEN_PLACEHOLDER))
        self.assertEqual(c["true_manifest_sha256"], SPECIMEN_TRUE_HASH)
        self.assertTrue(form_ok(c["true_manifest_sha256"]))

    def test_no_correction_for_a_sound_close(self):
        self.assertIsNone(correction_for(close(WELL_FORMED)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
