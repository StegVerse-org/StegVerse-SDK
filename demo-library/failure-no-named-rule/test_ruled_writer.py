"""Tests for failure specimen F-31 (the act under no named
rule). Each test is one claim of the lesson, run as an
experiment: the pin is the artifact's real SHA-256; the ruled
writer's entries carry all three fields; a tampered artifact
is refused with the refusal receipted; and the reader-side
check flags exactly the pre-rule-form entries."""
import hashlib
import re
import unittest

from ruled_writer import (REQUIRED_FIELDS, RULE_ARTIFACT_TEXT,
                          RULE_NAME, RULE_PIN, RuledWriter,
                          pre_rule_entry, reader_check)

DIGEST = ("626b4959a9f953dbe728a7c1c0ac73f8a42f3e9d5f4b18c85"
          "05e77c8144070a9")  # the rule digest anchored at AC 292


def writer(text=RULE_ARTIFACT_TEXT, pin=RULE_PIN):
    return RuledWriter(text, pin)


class PinTest(unittest.TestCase):
    def test_pinned_digest_is_the_artifacts_real_sha256(self):
        computed = hashlib.sha256(
            RULE_ARTIFACT_TEXT.encode("utf-8")).hexdigest()
        self.assertEqual(computed, RULE_PIN)

    def test_pin_is_well_formed(self):
        self.assertTrue(re.fullmatch(r"[0-9a-f]{64}", RULE_PIN))


class RuledEntryTest(unittest.TestCase):
    def test_entry_carries_all_three_fields(self):
        w = writer()
        out = w.write_entry(DIGEST, "an act under the rule")
        self.assertTrue(out["issued"])
        for f in REQUIRED_FIELDS:
            self.assertIn(f, out["entry"])

    def test_entry_names_the_rule(self):
        out = writer().write_entry(DIGEST, "an act")
        self.assertEqual(out["entry"]["governing_rule"], RULE_NAME)

    def test_absent_back_reference_is_stated_in_the_field(self):
        out = writer().write_entry(DIGEST, "an act")
        self.assertEqual(out["entry"]["back_reference"],
                         "ABSENT_NO_REFERENT")
        self.assertEqual(out["entry"]["reopening_condition"],
                         "NOT_INDETERMINATE")

    def test_explicit_back_reference_is_carried(self):
        out = writer().write_entry(DIGEST, "an act",
                                   back_reference="entry 291")
        self.assertEqual(out["entry"]["back_reference"], "entry 291")


class RefusalTest(unittest.TestCase):
    def test_tampered_artifact_is_refused(self):
        w = writer(text=RULE_ARTIFACT_TEXT + "5. (inserted)\n")
        out = w.write_entry(DIGEST, "an act")
        self.assertTrue(out["refused"])
        self.assertEqual(out["failed_predicate"],
                         "RULE_ARTIFACT_PIN_MISMATCH")
        self.assertEqual(w.entries, [])

    def test_refusal_is_receipted(self):
        w = writer(text=RULE_ARTIFACT_TEXT.replace("pin", "pim"))
        w.write_entry(DIGEST, "an act")
        self.assertEqual(len(w.refusals), 1)
        self.assertEqual(w.refusals[0]["pin"], RULE_PIN)
        self.assertNotEqual(w.refusals[0]["artifact_sha256"],
                            RULE_PIN)

    def test_wrong_pin_is_refused(self):
        w = writer(pin="0" * 64)
        out = w.write_entry(DIGEST, "an act")
        self.assertTrue(out["refused"])
        self.assertEqual(w.entries, [])


class ReaderCheckTest(unittest.TestCase):
    def test_flags_exactly_the_pre_rule_entries(self):
        w = writer()
        ruled = w.write_entry(DIGEST, "ruled act")["entry"]
        entries = [pre_rule_entry(DIGEST, "early act"), ruled,
                   pre_rule_entry(DIGEST, "another early act")]
        flagged = reader_check(entries)
        self.assertEqual(len(flagged), 2)
        self.assertEqual([f[0]["label"] for f in flagged],
                         ["early act", "another early act"])

    def test_names_all_three_missing_fields(self):
        flagged = reader_check([pre_rule_entry(DIGEST, "early")])
        self.assertEqual(sorted(flagged[0][1]),
                         sorted(REQUIRED_FIELDS))

    def test_ruled_entries_pass(self):
        w = writer()
        w.write_entry(DIGEST, "one")
        w.write_entry(DIGEST, "two")
        self.assertEqual(reader_check(w.entries), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
