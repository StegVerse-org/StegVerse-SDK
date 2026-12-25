"""Tests for failure specimen F-34 (the well-formed wrong
name). Each test is one claim of the lesson, run as an
experiment: the wrong name passes every form check, the
resolution check flags exactly the record whose name names
nothing, and the correction binds the answering name without
touching the filed record."""
import unittest

from names import (OFFLINE_TABLE, SPECIMEN_ANSWERING_NAME,
                   SPECIMEN_RECORDS, SPECIMEN_WRONG_NAME,
                   TableResolver, correction_for, form_ok, probe,
                   resolution_check, resolution_failure_reason)

RESOLVER = TableResolver(OFFLINE_TABLE)


class FormTest(unittest.TestCase):
    def test_wrong_name_passes_the_form_check(self):
        # The heart of the class: the defective name is
        # syntactically perfect.
        self.assertTrue(form_ok(SPECIMEN_WRONG_NAME))

    def test_answering_names_pass_the_form_check(self):
        self.assertTrue(form_ok(SPECIMEN_ANSWERING_NAME))
        self.assertTrue(form_ok("steglearn.stegverse.org"))

    def test_malformed_names_fail_the_form_check(self):
        self.assertFalse(form_ok("bnb_chain.stegverse.org"))
        self.assertFalse(form_ok("-bnb.stegverse.org"))
        self.assertFalse(form_ok("bnb..stegverse.org"))
        self.assertFalse(form_ok("stegverse"))
        self.assertFalse(form_ok(""))

    def test_form_check_alone_flags_nothing_in_the_specimen_set(self):
        # Run the F-02-style detection over the whole record
        # set: it condemns none of them, including the
        # defective record.
        flagged = [r for r in SPECIMEN_RECORDS
                   if not form_ok(r["answers_at"])]
        self.assertEqual(flagged, [])


class ResolutionTest(unittest.TestCase):
    def test_wrong_name_does_not_resolve(self):
        self.assertIsNone(RESOLVER.resolve(SPECIMEN_WRONG_NAME))
        self.assertFalse(probe(RESOLVER, SPECIMEN_WRONG_NAME))
        self.assertEqual(
            resolution_failure_reason(RESOLVER, SPECIMEN_WRONG_NAME),
            "does not resolve")

    def test_answering_names_resolve_and_answer(self):
        self.assertTrue(probe(RESOLVER, SPECIMEN_ANSWERING_NAME))
        self.assertTrue(probe(RESOLVER, "steglearn.stegverse.org"))
        self.assertIsNone(
            resolution_failure_reason(RESOLVER, SPECIMEN_ANSWERING_NAME))

    def test_flags_exactly_the_non_resolving_record(self):
        flagged = resolution_check(SPECIMEN_RECORDS, RESOLVER)
        self.assertEqual(len(flagged), 1)
        self.assertEqual(flagged[0][0]["answers_at"],
                         SPECIMEN_WRONG_NAME)
        self.assertEqual(flagged[0][1], "does not resolve")

    def test_sound_record_set_passes(self):
        sound = [r for r in SPECIMEN_RECORDS
                 if r["answers_at"] != SPECIMEN_WRONG_NAME]
        self.assertEqual(resolution_check(sound, RESOLVER), [])

    def test_resolving_but_silent_name_is_flagged(self):
        # A name can resolve and still name an absence: the
        # check's second half (the probe) condemns it.
        table = dict(OFFLINE_TABLE)
        table["quiet.stegverse.org"] = {"answers": False}
        resolver = TableResolver(table)
        records = [{"rail": "quiet",
                    "answers_at": "quiet.stegverse.org"}]
        flagged = resolution_check(records, resolver)
        self.assertEqual(len(flagged), 1)
        self.assertEqual(flagged[0][1],
                         "resolves, but nothing answers")


class CorrectionTest(unittest.TestCase):
    def test_correction_binds_the_answering_name(self):
        record = {"rail": "bnb", "answers_at": SPECIMEN_WRONG_NAME}
        c = correction_for(record)
        self.assertEqual(c["corrects_answers_at"],
                         SPECIMEN_WRONG_NAME)
        self.assertEqual(c["true_answers_at"],
                         SPECIMEN_ANSWERING_NAME)
        # The bound name is well-formed AND answers.
        self.assertTrue(form_ok(c["true_answers_at"]))
        self.assertTrue(probe(RESOLVER, c["true_answers_at"]))

    def test_correction_does_not_edit_the_filed_record(self):
        record = {"rail": "bnb", "answers_at": SPECIMEN_WRONG_NAME}
        before = dict(record)
        correction_for(record)
        self.assertEqual(record, before)
        self.assertEqual(record["answers_at"], SPECIMEN_WRONG_NAME)

    def test_no_correction_for_a_sound_record(self):
        record = {"rail": "bnb",
                  "answers_at": SPECIMEN_ANSWERING_NAME}
        self.assertIsNone(correction_for(record))


if __name__ == "__main__":
    unittest.main(verbosity=2)
