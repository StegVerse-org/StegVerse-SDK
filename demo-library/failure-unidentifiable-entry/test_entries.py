"""Tests for failure specimen F-30 (the entry a stranger
cannot identify). Each test is one claim of the lesson, run
as an experiment: below-standard entries fail the stranger
test on every question while their digests verify; the
additive cure entries bring the folded read to the standard;
and the originals' bytes are exactly what they were before
the cure."""
import hashlib
import unittest

import entries as E


class BelowStandardTest(unittest.TestCase):
    def test_all_below_standard_entries_fail(self):
        for entry in E.BELOW_STANDARD:
            self.assertFalse(E.identifiable(entry), entry)

    def test_each_question_unanswered(self):
        result = E.stranger_test(E.BELOW_STANDARD[0])
        self.assertEqual(result, {"binds": False,
                                  "whose": False,
                                  "referent": False})

    def test_two_word_label_is_not_a_binding(self):
        entry = E.BELOW_STANDARD[0]
        self.assertEqual(entry["label"], "weld placed")
        self.assertFalse(E.stranger_test(entry)["binds"])

    def test_digest_correct_yet_unidentifiable(self):
        # The binding verifies: the digest is the document's
        # own SHA-256. The entry still cannot be identified.
        for entry in E.BELOW_STANDARD:
            document = E.DOCUMENTS[entry["seq"]]
            digest = hashlib.sha256(
                document.encode("utf-8")).hexdigest()
            self.assertEqual(entry["digest"], digest)
            self.assertFalse(E.identifiable(entry))


class AtStandardTest(unittest.TestCase):
    def test_at_standard_entry_passes_without_cure(self):
        self.assertEqual(E.stranger_test(E.AT_STANDARD),
                         {"binds": True, "whose": True,
                          "referent": True})
        self.assertTrue(E.identifiable(E.AT_STANDARD))


class CureTest(unittest.TestCase):
    def test_cures_are_additive_entries(self):
        cures = E.build_cures()
        self.assertEqual(len(cures), len(E.BELOW_STANDARD))
        for cure in cures:
            self.assertEqual(cure["kind"],
                             "RECORD_SEARCHABILITY_CURE")
            self.assertIn(cure["cures_seq"],
                          [e["seq"] for e in E.BELOW_STANDARD])
        # The record grows by the cures; nothing is replaced.
        self.assertEqual(
            len(E.BELOW_STANDARD) + len(cures),
            2 * len(E.BELOW_STANDARD))

    def test_fold_passes_after_cure(self):
        folded = E.fold(E.BELOW_STANDARD, E.build_cures())
        for entry in folded:
            self.assertTrue(E.identifiable(entry), entry)

    def test_originals_byte_identical_after_cure(self):
        before = [E.entry_hash(e) for e in E.BELOW_STANDARD]
        folded = E.fold(E.BELOW_STANDARD, E.build_cures())
        after = [E.entry_hash(e) for e in E.BELOW_STANDARD]
        self.assertEqual(before, after)
        # The fold returns new objects; the originals still
        # lack the fields, exactly as filed.
        for original, merged in zip(E.BELOW_STANDARD, folded):
            self.assertIsNot(original, merged)
            self.assertNotIn("binds", original)

    def test_fold_never_overwrites_original_fields(self):
        entry = {"seq": 9, "digest": E.digest_of("x"),
                 "binds": "the thing the original names"}
        cure = E.cure_entry(9, {
            "binds": "a different thing the cure claims",
            "recorded_by": "the example lane's writer",
            "referent": "the referent stands in the record"})
        folded = E.fold([entry], [cure])
        self.assertEqual(folded[0]["binds"],
                         "the thing the original names")
        self.assertTrue(E.identifiable(folded[0]))

    def test_partial_cure_still_fails(self):
        cure = E.cure_entry(1, {
            "binds": "the genesis record of the example chain"})
        folded = E.fold([E.BELOW_STANDARD[0]], [cure])
        result = E.stranger_test(folded[0])
        self.assertTrue(result["binds"])
        self.assertFalse(result["whose"])
        self.assertFalse(result["referent"])
        self.assertFalse(E.identifiable(folded[0]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
