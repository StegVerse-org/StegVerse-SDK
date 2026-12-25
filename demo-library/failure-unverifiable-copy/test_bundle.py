"""Tests for failure specimen F-36 (the copy that cannot carry
the check). Each test is one claim of the lesson, run as an
experiment: the incomplete bundle is refused with exactly the
missing inputs named and no verdict issued; the complete
bundle reaches a verdict reading only its own files; a
tampered export changes the verdict."""
import os
import tempfile
import unittest

from bundle import REQUIRED_INPUTS, verify_bundle, write_chain

PAYLOADS = {
    "anchor-chain.jsonl": ["anchor genesis", "anchor act one"],
    "dcac-chain.jsonl": ["dcac genesis", "dcac act one"],
    "rail-ethereum.jsonl": ["eth genesis", "eth crossing"],
    "rail-polygon.jsonl": ["polygon genesis", "polygon crossing"],
    "rail-arbitrum.jsonl": ["arbitrum genesis", "arbitrum crossing"],
    "rail-bsc.jsonl": ["bsc genesis", "bsc crossing"],
}
CHAIN_ONLY = ["anchor-chain.jsonl", "dcac-chain.jsonl"]
RAILS = ["rail-ethereum.jsonl", "rail-polygon.jsonl",
         "rail-arbitrum.jsonl", "rail-bsc.jsonl"]


def build_bundle(directory, names):
    for name in names:
        write_chain(os.path.join(directory, name), PAYLOADS[name])


class CompleteBundleTest(unittest.TestCase):
    def test_complete_bundle_reaches_match(self):
        with tempfile.TemporaryDirectory() as d:
            build_bundle(d, REQUIRED_INPUTS)
            out = verify_bundle(d)
            self.assertFalse(out["refused"])
            self.assertEqual(out["verdict"], "MATCH")
            self.assertEqual(sorted(out["heads"]), sorted(REQUIRED_INPUTS))

    def test_extra_unrelated_files_do_not_change_the_verdict(self):
        with tempfile.TemporaryDirectory() as d:
            build_bundle(d, REQUIRED_INPUTS)
            with open(os.path.join(d, "notes.txt"), "w") as f:
                f.write("publisher commentary, not an input\n")
            out = verify_bundle(d)
            self.assertEqual(out["verdict"], "MATCH")


class IncompleteBundleTest(unittest.TestCase):
    def test_chain_only_bundle_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            build_bundle(d, CHAIN_ONLY)
            out = verify_bundle(d)
            self.assertTrue(out["refused"])

    def test_refusal_names_exactly_the_missing_rails(self):
        with tempfile.TemporaryDirectory() as d:
            build_bundle(d, CHAIN_ONLY)
            out = verify_bundle(d)
            self.assertEqual(sorted(out["missing"]), sorted(RAILS))

    def test_refusal_issues_no_verdict(self):
        with tempfile.TemporaryDirectory() as d:
            build_bundle(d, CHAIN_ONLY)
            out = verify_bundle(d)
            self.assertIsNone(out["verdict"])
            self.assertNotIn("heads", out)

    def test_empty_bundle_refuses_naming_all_six(self):
        with tempfile.TemporaryDirectory() as d:
            out = verify_bundle(d)
            self.assertTrue(out["refused"])
            self.assertEqual(sorted(out["missing"]),
                             sorted(REQUIRED_INPUTS))

    def test_one_missing_input_is_named_alone(self):
        with tempfile.TemporaryDirectory() as d:
            build_bundle(d, [n for n in REQUIRED_INPUTS
                             if n != "rail-bsc.jsonl"])
            out = verify_bundle(d)
            self.assertTrue(out["refused"])
            self.assertEqual(out["missing"], ["rail-bsc.jsonl"])


class NoFallbackTest(unittest.TestCase):
    def test_no_fallback_to_the_working_directory(self):
        # The missing rails exist in the working directory,
        # tampered. The verifier must still refuse: it reads
        # the bundle, not the directory the reader happens to
        # stand in.
        with tempfile.TemporaryDirectory() as bundle, \
                tempfile.TemporaryDirectory() as cwd:
            build_bundle(bundle, CHAIN_ONLY)
            for name in RAILS:
                write_chain(os.path.join(cwd, name),
                            ["decoy", "decoy tampered"])
            old = os.getcwd()
            try:
                os.chdir(cwd)
                out = verify_bundle(bundle)
            finally:
                os.chdir(old)
            self.assertTrue(out["refused"])
            self.assertEqual(sorted(out["missing"]), sorted(RAILS))

    def test_verdict_comes_from_the_bundle_not_a_decoy(self):
        # A tampered same-named file in the working directory
        # must not move the verdict of a complete bundle.
        with tempfile.TemporaryDirectory() as bundle, \
                tempfile.TemporaryDirectory() as cwd:
            build_bundle(bundle, REQUIRED_INPUTS)
            write_chain(os.path.join(cwd, "rail-polygon.jsonl"),
                        ["decoy", "decoy tampered"])
            old = os.getcwd()
            try:
                os.chdir(cwd)
                out = verify_bundle(bundle)
            finally:
                os.chdir(old)
            self.assertEqual(out["verdict"], "MATCH")


class TamperTest(unittest.TestCase):
    def test_tampered_rail_export_changes_the_verdict(self):
        with tempfile.TemporaryDirectory() as d:
            build_bundle(d, REQUIRED_INPUTS)
            path = os.path.join(d, "rail-polygon.jsonl")
            with open(path, encoding="utf-8") as f:
                text = f.read()
            with open(path, "w", encoding="utf-8") as f:
                f.write(text.replace("polygon crossing",
                                     "polygon crossing altered"))
            out = verify_bundle(d)
            self.assertFalse(out["refused"])
            self.assertEqual(out["verdict"], "MISMATCH")
            self.assertEqual(out["failed_input"], "rail-polygon.jsonl")

    def test_tampered_chain_export_changes_the_verdict(self):
        with tempfile.TemporaryDirectory() as d:
            build_bundle(d, REQUIRED_INPUTS)
            path = os.path.join(d, "anchor-chain.jsonl")
            with open(path, encoding="utf-8") as f:
                lines = f.readlines()
            lines[0] = lines[0].replace("anchor genesis",
                                        "anchor genesis altered")
            with open(path, "w", encoding="utf-8") as f:
                f.writelines(lines)
            out = verify_bundle(d)
            self.assertEqual(out["verdict"], "MISMATCH")
            self.assertEqual(out["failed_input"], "anchor-chain.jsonl")


if __name__ == "__main__":
    unittest.main(verbosity=2)
