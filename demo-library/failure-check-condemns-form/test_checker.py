"""Tests for failure specimen F-29 (the check that condemns
the valid form). Each test is one claim of the lesson, run as
an experiment: the data verifies while the v1 check condemns
it on form alone; the v2 amendment - carried as a RULE_CHANGE
- accepts it; genuinely malformed entries are still refused;
and the data file's bytes are identical before and after the
amendment, because the amendment moved the rule, not the
data."""
import hashlib
import os
import unittest

import checker
import data

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(HERE, "data.py")


def file_sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


class IntegrityTest(unittest.TestCase):
    def test_entry_hash_recomputes(self):
        e = data.entry()
        digest = hashlib.sha256(e["text"].encode("utf-8")).hexdigest()
        self.assertEqual(digest, e["hash"])
        self.assertTrue(checker.hash_ok(e))

    def test_stored_hash_is_the_lessons_printed_hash(self):
        self.assertEqual(
            data.ENTRY_HASH,
            "912d4b204352bf39d013af045a0c30aeeda65d32c3f0811704647"
            "12364d54f6e")


class V1CondemnsTest(unittest.TestCase):
    def test_v1_refuses_the_contributor_form(self):
        ok, reason = checker.check_v1(data.entry())
        self.assertFalse(ok)
        self.assertIn("form:", reason)

    def test_v1_refusal_is_form_not_integrity(self):
        e = data.entry()
        self.assertTrue(checker.hash_ok(e))
        ok, reason = checker.check_v1(e)
        self.assertFalse(ok)
        self.assertNotIn("integrity", reason)


class V2AcceptsTest(unittest.TestCase):
    def test_v2_accepts_the_contributor_form(self):
        ok, reason = checker.check_v2(data.entry())
        self.assertTrue(ok, reason)

    def test_v2_rule_declares_its_amendment(self):
        v1 = checker.load_rule(checker.RULE_V1)
        v2 = checker.load_rule(checker.RULE_V2)
        self.assertEqual(v2["amends"], v1["version"])
        self.assertEqual(v2["carried_as"], "RULE_CHANGE")
        self.assertGreater(int(v2["version"]), int(v1["version"]))


class StillRefusedTest(unittest.TestCase):
    def test_v2_refuses_a_wrong_hash(self):
        ok, reason = checker.check_v2(data.wrong_hash_entry())
        self.assertFalse(ok)
        self.assertIn("integrity", reason)

    def test_v2_refuses_a_tampered_text(self):
        e = data.tampered_entry()
        self.assertFalse(checker.hash_ok(e))
        ok, reason = checker.check_v2(e)
        self.assertFalse(ok)
        self.assertIn("integrity", reason)

    def test_v2_refuses_a_missing_field(self):
        e = data.missing_field_entry()
        self.assertTrue(checker.hash_ok(e))
        ok, reason = checker.check_v2(e)
        self.assertFalse(ok)
        self.assertIn("form:", reason)


class DataUnchangedTest(unittest.TestCase):
    def test_data_bytes_identical_across_the_amendment(self):
        before = file_sha256(DATA_FILE)
        # Apply both checks: v1 condemns, v2 accepts.
        self.assertFalse(checker.check_v1(data.entry())[0])
        self.assertTrue(checker.check_v2(data.entry())[0])
        after = file_sha256(DATA_FILE)
        self.assertEqual(before, after)

    def test_amendment_lives_in_the_rule_artifacts_not_the_data(self):
        # The two rule versions are separate artifacts beside
        # the data; neither is the data module.
        self.assertTrue(os.path.exists(checker.RULE_V1))
        self.assertTrue(os.path.exists(checker.RULE_V2))
        self.assertNotEqual(os.path.abspath(checker.RULE_V1),
                            os.path.abspath(DATA_FILE))
        self.assertNotEqual(os.path.abspath(checker.RULE_V2),
                            os.path.abspath(DATA_FILE))
        v1 = checker.load_rule(checker.RULE_V1)
        v2 = checker.load_rule(checker.RULE_V2)
        self.assertNotEqual(v1["field_order"], v2["field_order"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
