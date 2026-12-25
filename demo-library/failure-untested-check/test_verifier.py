"""Tests for failure specimen F-37 (the check that has never
refused). Each test is one claim of the lesson, run as an
experiment: the intact record passes both verifiers; the
truncated and re-based records pass the links-only verifier —
the historical failure, reproduced — and are refused by the
ends verifier for the named reasons; the altered text is
refused by both, at the broken link."""
import unittest

from verifier import (GENESIS, NEGATIVES, TRANSFORMS, alter_text,
                      build_chain, drop_genesis, genuine_record,
                      truncate_last, verifier_ends, verifier_middle)

LESSON_ANCHOR = ("6594b118aff6163c0f2f3a2c11ea0864281301a16ddf253c0591"
                 "b834b43ea2d8")
LESSON_FIRST = ("e381c9236cc565cbee7a3ee0714ae3c9f3e463c17f9d53469b98d"
                "6bac0e75441")


class GenuineRecordTest(unittest.TestCase):
    def test_chain_is_the_lesson_chain(self):
        entries = build_chain(
            ["the record opens", "a crossing is proposed",
             "the crossing is allowed", "a receipt is issued",
             "the receipt is anchored", "the record closes"])
        self.assertEqual(entries[0]["prev"], GENESIS)
        self.assertEqual(entries[0]["hash"], LESSON_FIRST)
        record = genuine_record()
        self.assertEqual(record["count"], 6)
        self.assertEqual(record["anchor"], LESSON_ANCHOR)

    def test_intact_passes_middle(self):
        ok, _ = verifier_middle(genuine_record())
        self.assertTrue(ok)

    def test_intact_passes_ends(self):
        ok, _ = verifier_ends(genuine_record())
        self.assertTrue(ok)


class TruncationTest(unittest.TestCase):
    def test_truncated_passes_middle(self):
        # The historical failure, reproduced: the links-only
        # verifier never counted and never looked at the end.
        ok, _ = verifier_middle(truncate_last(genuine_record()))
        self.assertTrue(ok)

    def test_truncated_refused_by_ends(self):
        ok, _ = verifier_ends(truncate_last(genuine_record()))
        self.assertFalse(ok)

    def test_truncated_ends_reason_names_count(self):
        _, reason = verifier_ends(truncate_last(genuine_record()))
        self.assertIn("count", reason)
        self.assertIn("5 entries against a stated 6", reason)


class GenesisDropTest(unittest.TestCase):
    def test_genesis_dropped_passes_middle(self):
        # The links-only verifier takes the first hash it is
        # handed as its starting point and never asks what the
        # chain hangs from.
        ok, _ = verifier_middle(drop_genesis(genuine_record()))
        self.assertTrue(ok)

    def test_genesis_dropped_refused_by_ends(self):
        ok, _ = verifier_ends(drop_genesis(genuine_record()))
        self.assertFalse(ok)

    def test_genesis_dropped_reason_names_genesis(self):
        _, reason = verifier_ends(drop_genesis(genuine_record()))
        self.assertIn("genesis termination", reason)


class AlteredTextTest(unittest.TestCase):
    def test_text_altered_refused_by_middle(self):
        ok, reason = verifier_middle(alter_text(genuine_record()))
        self.assertFalse(ok)
        self.assertIn("link break at entry 4", reason)

    def test_text_altered_refused_by_ends(self):
        ok, reason = verifier_ends(alter_text(genuine_record()))
        self.assertFalse(ok)
        self.assertIn("link break at entry 4", reason)


class NegativeSuiteTest(unittest.TestCase):
    def test_negatives_carry_all_three_variants(self):
        self.assertEqual({n["name"] for n in NEGATIVES},
                         {"truncate_last", "drop_genesis", "alter_text"})

    def test_every_negative_gets_its_stated_verdicts(self):
        # The suite as data, executed: for each variant, both
        # verifiers owe the verdict the data names, and every
        # refusal names the reason the data names.
        for neg in NEGATIVES:
            variant = TRANSFORMS[neg["transform"]](genuine_record())
            m_ok, m_reason = verifier_middle(variant)
            e_ok, e_reason = verifier_ends(variant)
            self.assertEqual(m_ok, neg["middle_passes"], neg["name"])
            self.assertEqual(e_ok, neg["ends_passes"], neg["name"])
            if not neg["ends_passes"]:
                self.assertIn(neg["ends_reason"], e_reason, neg["name"])
            if not neg["middle_passes"]:
                self.assertIn(neg["middle_reason"], m_reason, neg["name"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
