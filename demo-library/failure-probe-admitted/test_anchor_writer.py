"""Tests for failure specimen F-28 (the probe admitted). Each
test is one claim of the lesson, run as an experiment: the
unvalidated door reproduces the historical admission, the
reader-side census flags exactly the self-condemning entries,
and the fail-closed door refuses emptiness as well as
malformation, with the refusals receipted."""
import unittest

from anchor_writer import (ABSENT_REFERENT, NULL_DIGEST,
                           SPECIMEN_ENTRY_9, SPECIMEN_ENTRY_11,
                           FailClosedWriter, UnvalidatedWriter,
                           census, correction_for, form_ok,
                           is_null_digest)


def entry(digest, label="anchor act"):
    return {"digest": digest, "label": label}


class NullDigestTest(unittest.TestCase):
    def test_null_digest_is_64_zeros(self):
        self.assertEqual(NULL_DIGEST, "0" * 64)
        self.assertTrue(is_null_digest(SPECIMEN_ENTRY_9["digest"]))

    def test_null_digest_passes_the_form_check(self):
        # The F-28 point: form is one predicate, emptiness
        # another. The null digest satisfies F-02's form.
        self.assertTrue(form_ok(NULL_DIGEST))

    def test_genuine_digest_is_not_null(self):
        self.assertFalse(is_null_digest(SPECIMEN_ENTRY_11["digest"]))
        self.assertTrue(form_ok(SPECIMEN_ENTRY_11["digest"]))


class UnvalidatedWriterTest(unittest.TestCase):
    def test_reproduces_the_historical_failure(self):
        w = UnvalidatedWriter()
        out = w.issue(dict(SPECIMEN_ENTRY_9))
        self.assertTrue(out["issued"])
        self.assertEqual(len(w.issued), 1)
        self.assertEqual(w.issued[0]["digest"], NULL_DIGEST)


class FailClosedWriterTest(unittest.TestCase):
    def test_refuses_the_null_digest_and_receipts_it(self):
        w = FailClosedWriter()
        out = w.issue(dict(SPECIMEN_ENTRY_9))
        self.assertTrue(out["refused"])
        self.assertEqual(out["failed_predicate"], "NULL_DIGEST")
        self.assertEqual(w.issued, [])
        self.assertEqual(len(w.refusals), 1)
        self.assertEqual(w.refusals[0]["digest"], NULL_DIGEST)

    def test_refuses_an_empty_referent_as_a_digest(self):
        w = FailClosedWriter()
        out = w.issue(entry(ABSENT_REFERENT))
        self.assertTrue(out["refused"])
        self.assertEqual(out["failed_predicate"], "DIGEST_MALFORMED")

    def test_refuses_a_short_digest(self):
        w = FailClosedWriter()
        out = w.issue(entry("58177d9d"))
        self.assertTrue(out["refused"])
        self.assertEqual(w.issued, [])

    def test_admits_the_correction_entrys_digest(self):
        w = FailClosedWriter()
        out = w.issue(dict(SPECIMEN_ENTRY_11))
        self.assertTrue(out["issued"])
        self.assertEqual(w.refusals, [])


class CensusTest(unittest.TestCase):
    def test_flags_entry_9_in_a_mixed_set(self):
        entries = [entry(SPECIMEN_ENTRY_11["digest"], "act one"),
                   dict(SPECIMEN_ENTRY_9),
                   dict(SPECIMEN_ENTRY_11)]
        flagged = census(entries)
        self.assertEqual(len(flagged), 1)
        self.assertEqual(flagged[0][0]["digest"], NULL_DIGEST)
        self.assertIn("null digest", flagged[0][1])

    def test_does_not_flag_the_correction_entry(self):
        self.assertEqual(census([dict(SPECIMEN_ENTRY_11)]), [])

    def test_flags_a_probe_label_on_a_genuine_digest(self):
        e = entry(SPECIMEN_ENTRY_11["digest"],
                  "route probe - must refuse")
        flagged = census([e])
        self.assertEqual(len(flagged), 1)
        self.assertIn("label condemns", flagged[0][1])

    def test_flags_an_empty_referent_standing_as_a_digest(self):
        flagged = census([entry(ABSENT_REFERENT)])
        self.assertEqual(len(flagged), 1)
        self.assertIn("empty referent", flagged[0][1])


class CorrectionTest(unittest.TestCase):
    def test_correction_names_the_condemned_entry(self):
        c = correction_for(dict(SPECIMEN_ENTRY_9))
        self.assertEqual(c["corrects"]["digest"], NULL_DIGEST)
        self.assertIn("stands as filed", c["form"])

    def test_no_correction_for_a_sound_entry(self):
        self.assertIsNone(correction_for(dict(SPECIMEN_ENTRY_11)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
