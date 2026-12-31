"""Work assessment determination: schema, three form rules and the specimen outcomes."""
import copy
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPECIMENS = ROOT / "examples" / "work-assessment"
spec = importlib.util.spec_from_file_location("validate_work_assessment", ROOT / "scripts/validate_work_assessment.py")
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)


def specimen(name):
    return json.loads((SPECIMENS / f"{name}.json").read_text(encoding="utf-8"))


def mixed():
    determination = specimen("mixed")
    return determination, determination["parts"][-1]


class WorkAssessmentTests(unittest.TestCase):
    def assert_denied(self, determination, rule):
        result = validator.assess(determination)
        self.assertEqual((result["disposition"], result["failed_rules"]), ("DENY", [rule]), result)

    def test_all_local_specimen_is_valid(self):
        classes = {part["carrier_class"] for part in specimen("all-local")["parts"]}
        self.assertNotIn("HOSTED_LANE_REQUIRED", classes)
        self.assertEqual(validator.assess(specimen("all-local"))["disposition"], "ALLOW")

    def test_mixed_specimen_is_valid(self):
        determination = specimen("mixed")
        hosted = [p for p in determination["parts"] if p["carrier_class"] == "HOSTED_LANE_REQUIRED"]
        self.assertEqual(len(hosted), 1)
        self.assertEqual(validator.assess(determination)["disposition"], "ALLOW")

    def test_defective_specimen_names_the_failing_rule(self):
        self.assert_denied(specimen("defective"), "HOSTED_PART_CARRIES_RETURN_SPECIFICATION")

    def test_each_hosted_part_field_is_required_by_its_rule(self):
        for field, rule in validator.HOSTED_PART_RULES.items():
            determination, hosted = mixed()
            del hosted[field]
            self.assert_denied(determination, rule)

    def test_empty_hosted_part_fields_do_not_satisfy_their_rules(self):
        for field, empty in (("reason", " \n"), ("budget_bound", {}), ("return_specification", [])):
            determination, hosted = mixed()
            hosted[field] = empty
            self.assert_denied(determination, validator.HOSTED_PART_RULES[field])

    def test_budget_bound_needs_every_manifest_field(self):
        for field in list(mixed()[1]["budget_bound"]):
            determination, hosted = mixed()
            del hosted["budget_bound"][field]
            self.assert_denied(determination, "HOSTED_PART_CARRIES_BUDGET_BOUND")

    def test_local_part_may_not_carry_hosted_fields(self):
        _, hosted = mixed()
        for field in validator.HOSTED_PART_RULES:
            determination = specimen("all-local")
            determination["parts"][0][field] = copy.deepcopy(hosted[field])
            self.assert_denied(determination, "ASSESSMENT_SCHEMA")

    def test_schema_defects_are_denied(self):
        for change in ({"parts": []}, {"work_unit_id": ""}, {"parts": ["not-a-part"]}, {"unknown": 1}):
            self.assert_denied({**specimen("all-local"), **change}, "ASSESSMENT_SCHEMA")
        self.assert_denied([], "ASSESSMENT_SCHEMA")

    def test_unreadable_determination_fails_closed(self):
        result = validator.assess_file(SPECIMENS / "absent.json")
        self.assertEqual(result["disposition"], "FAIL_CLOSED")


if __name__ == "__main__":
    unittest.main()
