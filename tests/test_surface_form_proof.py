import copy
import io
import json
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import surface_form_proof as proof


ROOT = Path(__file__).resolve().parents[1]
DERIVED = "fixtures/surface_form/derived/descriptor.json"
RESIDENT = "fixtures/surface_form/resident/descriptor.json"


def descriptor(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class SurfaceFormProofTests(unittest.TestCase):
    def test_derived_surface_is_recomputed(self):
        report = proof.grade(descriptor(DERIVED), DERIVED)
        self.assertEqual(report["determination"], "CONFORMANT")
        self.assertEqual([report["elements"][key]["verdict"] for key in ("F1", "F2", "F3", "F4")],
                         ["PASS"] * 4)
        self.assertEqual(report["elements"]["F3"]["comparisons"], [{
            "answer_class": "balance", "served": {"balance": 6},
            "recomputed": {"balance": 6}, "result": "MATCH",
        }])

    def test_resident_fails_with_specific_evidence(self):
        report = proof.grade(descriptor(RESIDENT), RESIDENT)
        self.assertEqual(report["determination"], "NON_CONFORMANT")
        for key in ("F1", "F2", "F3"):
            self.assertEqual(report["elements"][key]["verdict"], "FAIL")
        self.assertTrue(any("state =" in item["detail"] for item in report["elements"]["F1"]["evidence"]))
        self.assertTrue(any("time.sleep" in item["detail"] for item in report["elements"]["F2"]["evidence"]))
        self.assertTrue(any("json.dumps(state)" in item["detail"] for item in report["elements"]["F3"]["evidence"]))
        self.assertTrue(any("derivation" in item["detail"] for item in report["elements"]["F3"]["evidence"]))

    def test_mismatch_and_execution_failure_fail_closed(self):
        with patch.object(proof, "execute", side_effect=[{"balance": 6}, {"balance": 7}]):
            report = proof.grade(descriptor(DERIVED), DERIVED)
        self.assertEqual(report["determination"], "NON_CONFORMANT")
        self.assertEqual(report["elements"]["F3"]["comparisons"][0]["result"], "MISMATCH")
        with patch.object(proof, "execute", side_effect=ValueError("invalid result")):
            report = proof.grade(descriptor(DERIVED), DERIVED)
        self.assertEqual(report["elements"]["F3"]["verdict"], "FAIL")

    def test_missing_unknown_and_additional_classes_fail_closed(self):
        original = descriptor(DERIVED)
        for classes in ([], [{"name": "balance", "derivation": None}],
                        original["answer_classes"] + [{"name": "other", "derivation": None}]):
            altered = copy.deepcopy(original)
            altered["answer_classes"] = classes
            self.assertEqual(proof.grade(altered, DERIVED)["elements"]["F3"]["verdict"], "FAIL")

    def test_unverified_code_record_and_outside_paths_fail_closed(self):
        original = descriptor(DERIVED)
        for field, value in (("code", "fixtures/surface_form/resident/surface.py"),
                             ("code", "../../etc/passwd")):
            altered = copy.deepcopy(original)
            altered["deployment"][field] = value
            self.assertEqual(proof.grade(altered, DERIVED)["determination"], "NON_CONFORMANT")
        altered = copy.deepcopy(original)
        altered["record_basis"] = ["fixtures/surface_form/resident/record.json"]
        report = proof.grade(altered, DERIVED)
        self.assertEqual(report["elements"]["F1"]["verdict"], "FAIL")
        self.assertEqual(report["elements"]["F3"]["verdict"], "FAIL")
        self.assertIsNone(proof.local_file("/etc/passwd"))
        self.assertIsNone(proof.local_file("../../etc/passwd"))
        altered = copy.deepcopy(original)
        altered["deployment"]["additional_code"] = "fixtures/surface_form/resident/surface.py"
        self.assertEqual(proof.grade(altered, DERIVED)["determination"], "NON_CONFORMANT")

    def test_surface_accepts_post_without_reading_or_gating_input(self):
        application = runpy.run_path(str(ROOT / "fixtures/surface_form/derived/surface.py"))["application"]
        statuses = []
        result = application({"REQUEST_METHOD": "POST", "wsgi.input": io.BytesIO(b"anything")},
                             lambda status, headers: statuses.append(status))
        self.assertEqual(statuses, ["202 Accepted"])
        self.assertEqual(json.loads(b"".join(result)), {"accepted": True})

    def test_cli_fails_a_nonconformant_surface_unless_expected(self):
        command = [sys.executable, str(ROOT / "tools/surface_form_proof.py"), RESIDENT,
                   "--output", "surface-form-resident", "--check"]
        self.assertEqual(subprocess.run(command, cwd=ROOT, capture_output=True).returncode, 1)
        self.assertEqual(subprocess.run(command + ["--expect", "NON_CONFORMANT"],
                                        cwd=ROOT, capture_output=True).returncode, 0)

    def test_cli_never_overwrites_its_descriptor(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "determinations").mkdir()
            source = root / "determinations" / "surface.json"
            original = json.dumps({"surface": "test", "deployment": {}, "record_basis": [],
                                   "answer_classes": []})
            source.write_text(original)
            with patch.object(proof, "ROOT", root), patch.object(
                sys, "argv", ["proof", "determinations/surface.json", "--output", "surface"]
            ):
                with self.assertRaises(SystemExit):
                    proof.main()
            self.assertEqual(source.read_text(), original)


if __name__ == "__main__":
    unittest.main()
