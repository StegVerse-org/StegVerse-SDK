"""Tests for failure specimen F-33 (the field the builder
dropped). Each test is one claim of the lesson, run as an
experiment: the buggy builder reproduces the AC 324 defect,
the form check alone passes the defective close, the
completeness check condemns it, the guarded builder refuses
it with the refusal receipted, and the AC 325 binding form
supplies the missing binding without editing the close."""
import copy
import unittest

from close_builder import (BuggyBuilder, GuardedBuilder,
                           binding_entry, completeness_check,
                           form_check, reader_verdict)

HEAD = ("e37f676bd7f079e9137e41b93aade90a588bad620ed8adf88b4c4c"
        "1902da9a60")  # the true hash bound at AC 334 (F-02)
MANIFEST = ("54f91bb0234d347616ca8baf7b954e8fa14062719def2734"
            "5bc64a39a712d17b")  # the AC 357 close digest


def fields_without_manifest():
    return {"segment_id": "rail-ethereum", "span": "1-5",
            "head_sha256": HEAD}


def complete_close():
    close = fields_without_manifest()
    close["manifest_sha256"] = MANIFEST
    return close


class BuggyBuilderTest(unittest.TestCase):
    def test_drops_the_separately_passed_manifest(self):
        close = BuggyBuilder().build(fields_without_manifest(),
                                     manifest_sha256=MANIFEST)
        self.assertNotIn("manifest_sha256", close)

    def test_defective_close_passes_a_form_only_check(self):
        close = BuggyBuilder().build(fields_without_manifest(),
                                     manifest_sha256=MANIFEST)
        self.assertEqual(form_check(close), [])

    def test_defective_close_fails_completeness(self):
        close = BuggyBuilder().build(fields_without_manifest(),
                                     manifest_sha256=MANIFEST)
        self.assertEqual(completeness_check(close),
                         ["manifest_sha256"])


class CompletenessCheckTest(unittest.TestCase):
    def test_complete_close_passes_both_checks(self):
        close = complete_close()
        self.assertEqual(completeness_check(close), [])
        self.assertEqual(form_check(close), [])
        self.assertEqual(reader_verdict(close), ("PASS", None, []))

    def test_names_each_missing_field(self):
        close = {"segment_id": "rail-ethereum"}
        self.assertEqual(completeness_check(close),
                         ["span", "head_sha256", "manifest_sha256"])

    def test_verdict_condemns_at_the_completeness_stage(self):
        close = BuggyBuilder().build(fields_without_manifest(),
                                     manifest_sha256=MANIFEST)
        verdict, stage, detail = reader_verdict(close)
        self.assertEqual(verdict, "FAIL")
        self.assertEqual(stage, "completeness")
        self.assertEqual(detail, ["manifest_sha256"])

    def test_form_check_still_catches_a_malformed_present_field(self):
        close = complete_close()
        close["manifest_sha256"] = "e37f676bPLACEHOLDER"
        self.assertEqual(completeness_check(close), [])
        verdict, stage, _ = reader_verdict(close)
        self.assertEqual((verdict, stage), ("FAIL", "form"))


class GuardedBuilderTest(unittest.TestCase):
    def test_refuses_an_incomplete_close_and_receipts_it(self):
        b = GuardedBuilder()
        out = b.build(fields_without_manifest())
        self.assertTrue(out["refused"])
        self.assertEqual(out["failed_predicate"],
                         "SEGMENT_CLOSE_INCOMPLETE")
        self.assertEqual(out["missing_fields"], ["manifest_sha256"])
        self.assertEqual(b.issued, [])
        self.assertEqual(len(b.refusals), 1)
        self.assertEqual(b.refusals[0]["segment_id"], "rail-ethereum")

    def test_merges_the_separate_manifest_and_issues(self):
        b = GuardedBuilder()
        out = b.build(fields_without_manifest(),
                      manifest_sha256=MANIFEST)
        self.assertTrue(out["issued"])
        self.assertEqual(out["close"]["manifest_sha256"], MANIFEST)
        self.assertEqual(completeness_check(out["close"]), [])
        self.assertEqual(b.refusals, [])


class BindingEntryTest(unittest.TestCase):
    def test_binding_supplies_the_missing_binding(self):
        close = BuggyBuilder().build(fields_without_manifest(),
                                     manifest_sha256=MANIFEST)
        entry = binding_entry(close, MANIFEST)
        self.assertEqual(entry["kind"], "PQ_MANIFEST_BINDING")
        self.assertEqual(entry["corrects_segment"], "rail-ethereum")
        self.assertEqual(entry["manifest_sha256"], MANIFEST)

    def test_binding_leaves_the_close_unchanged(self):
        close = BuggyBuilder().build(fields_without_manifest(),
                                     manifest_sha256=MANIFEST)
        before = copy.deepcopy(close)
        binding_entry(close, MANIFEST)
        self.assertEqual(close, before)
        self.assertNotIn("manifest_sha256", close)


if __name__ == "__main__":
    unittest.main(verbosity=2)
