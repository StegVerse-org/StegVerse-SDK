"""Tests for failure specimen F-01 (silent truncation at the
write). Each test is one claim of the lesson, run as an
experiment: the failure reproduces under the truncating writer
and replay does not see it, the twin comparison detects it
exactly, the record alone yields indications and no verdict,
and the remediation restores what a twin holds and names the
rest."""
import unittest

from label_writer import (AC_11, AC_304, AC_324, AC_326, DCAC_30, DCAC_31,
                          LIMIT, FullWriter, TruncatingWriter, detect_cut,
                          indications, mapping, replay, twin_label)

DIGEST_A, DIGEST_B, DIGEST_C = "a" * 64, "b" * 64, "c" * 64


class RecordTest(unittest.TestCase):
    """The public-record texts are what the lesson says they are."""

    def test_lengths(self):
        self.assertEqual([len(AC_324), len(DCAC_30)], [200, 218])
        self.assertEqual([len(AC_326), len(DCAC_31)], [217, 217])
        self.assertEqual([len(AC_304), len(AC_11)], [200, 200])

    def test_ac_324_is_a_prefix_of_its_twin(self):
        self.assertTrue(DCAC_30.startswith(AC_324))
        self.assertTrue(AC_324.endswith("segment.manifest_sha25"))


class FailureTest(unittest.TestCase):
    def test_the_writer_cuts_without_a_sign(self):
        entry = TruncatingWriter().write(DIGEST_A, DCAC_30)
        self.assertEqual(entry["payload"]["label"], AC_324)
        self.assertEqual(sorted(entry), ["hash", "payload", "prev", "seq"])
        self.assertEqual(sorted(entry["payload"]), ["digest", "label"])

    def test_a_short_label_is_untouched(self):
        self.assertEqual(TruncatingWriter().write(DIGEST_A, "short")["payload"]["label"], "short")

    def test_replay_matches_over_cut_labels(self):
        writer = TruncatingWriter()
        writer.write(DIGEST_A, DCAC_30)
        writer.write(DIGEST_B, DCAC_31)
        self.assertEqual(replay(writer.entries), "MATCH")

    def test_replay_still_catches_a_later_edit(self):
        writer = TruncatingWriter()
        writer.write(DIGEST_A, DCAC_30)
        writer.entries[0]["payload"]["label"] = DCAC_30
        self.assertEqual(replay(writer.entries), "DIVERGED")


class DetectionTest(unittest.TestCase):
    def test_pair_a_is_cut_at_200(self):
        found = detect_cut(AC_324, DCAC_30)
        self.assertEqual(found["verdict"], "CUT")
        self.assertEqual(found["position"], 200)
        self.assertEqual(found["lost"], "6; span in entries")
        self.assertEqual(len(found["lost"]), 18)

    def test_pair_b_is_intact(self):
        self.assertEqual(detect_cut(AC_326, DCAC_31)["verdict"], "INTACT")

    def test_no_twin_is_no_verdict(self):
        for label in (AC_304, AC_11):
            found = detect_cut(label, None)
            self.assertEqual(found["verdict"], "NO_TWIN")
            self.assertNotIn("lost", found)

    def test_a_twin_with_other_wording_cannot_say_what_was_lost(self):
        found = detect_cut("WELD 1 OF 2: the terminal", "WELD 2 OF 2: the terminal, and more")
        self.assertEqual(found["verdict"], "DIFFERENT_TEXT")
        self.assertNotIn("lost", found)

    def test_twins_are_found_by_digest(self):
        anchor, twin = TruncatingWriter(), FullWriter()
        cut = anchor.write(DIGEST_A, DCAC_30)
        twin.write(DIGEST_B, DCAC_31)
        twin.write(DIGEST_A, DCAC_30)
        self.assertEqual(twin_label(cut, twin.entries), DCAC_30)
        self.assertIsNone(twin_label(anchor.write(DIGEST_C, AC_304), twin.entries))


class RecordAloneTest(unittest.TestCase):
    """The open question: the record alone gives indications only."""

    def test_cut_labels_carry_both_signs(self):
        flags = indications([AC_324, AC_304, AC_11, "short label."])
        for flag in flags[:3]:
            self.assertEqual(flag["grade"], "INDICATION")
            self.assertEqual(flag["signs"], ["AT_SHARED_LONGEST_LENGTH", "ENDS_INSIDE_A_WORD"])
        self.assertEqual(flags[3], {"grade": "NONE", "signs": []})

    def test_an_honest_label_at_the_limit_is_flagged_too(self):
        honest = ("x" * (LIMIT - 1)) + "."
        other = "y" * LIMIT
        self.assertEqual(TruncatingWriter().write(DIGEST_A, honest)["payload"]["label"], honest)
        flags = indications([honest, other])
        self.assertEqual(flags[0]["signs"], ["AT_SHARED_LONGEST_LENGTH"])

    def test_a_cut_at_a_sentence_end_below_the_longest_leaves_no_sign(self):
        intended = "A complete sentence." + " and a tail that is lost"
        written = intended[:20]
        flags = indications([written, "a longer label that sets the longest length on this chain."])
        self.assertEqual(flags[0], {"grade": "NONE", "signs": []})
        self.assertEqual(detect_cut(written, intended)["verdict"], "CUT")

    def test_no_indication_is_ever_a_verdict(self):
        for flag in indications([AC_324, AC_304, AC_11, AC_326]):
            self.assertIn(flag["grade"], ("INDICATION", "NONE"))


class RemediationTest(unittest.TestCase):
    def test_the_cured_writer_keeps_every_character(self):
        entry = FullWriter().write(DIGEST_B, DCAC_31)
        self.assertEqual(entry["payload"]["label"], AC_326)
        self.assertEqual(len(entry["payload"]["label"]), 217)

    def test_the_mapping_restores_and_names(self):
        anchor, twin = TruncatingWriter(), FullWriter()
        anchor.write(DIGEST_A, DCAC_30)   # cut, twin holds the full text
        anchor.write(DIGEST_B, "short")   # whole
        anchor.write(DIGEST_C, AC_304)    # at the limit, no twin
        twin.write(DIGEST_A, DCAC_30)
        twin.write(DIGEST_B, "short")
        before = [dict(e, payload=dict(e["payload"])) for e in anchor.entries]
        result = mapping(anchor.entries, twin.entries)
        self.assertEqual(result["recovered"], {1: DCAC_30})
        self.assertEqual(result["at_limit_without_twin"], [3])
        self.assertEqual(anchor.entries, before)          # nothing filed is edited
        self.assertEqual(replay(anchor.entries), "MATCH")


if __name__ == "__main__":
    unittest.main()
