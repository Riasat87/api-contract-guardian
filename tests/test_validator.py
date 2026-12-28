import json
import tempfile
import unittest
from pathlib import Path

from api_contract_guardian.cli import main
from api_contract_guardian.validator import validate

CONTRACT = {
    "type": "object",
    "required": ["id", "email", "role"],
    "additional_properties": False,
    "properties": {
        "id": {"type": "integer", "minimum": 1},
        "email": {"type": "string", "format": "email"},
        "role": {"type": "string", "enum": ["admin", "tester", "viewer"]},
        "tags": {"type": "array", "max_items": 3, "items": {"type": "string"}},
        "profile": {
            "type": "object",
            "required": ["name"],
            "properties": {"name": {"type": "string", "min_length": 2}},
        },
    },
}
GOOD = {"id": 7, "email": "qa@example.com", "role": "tester", "tags": ["smoke"]}


class ValidateTests(unittest.TestCase):
    def test_valid_payload_passes(self):
        self.assertEqual(validate(CONTRACT, GOOD), [])

    def test_missing_required_field(self):
        payload = {k: v for k, v in GOOD.items() if k != "email"}
        paths = [v.path for v in validate(CONTRACT, payload)]
        self.assertIn("$.email", paths)

    def test_wrong_type_and_bool_is_not_integer(self):
        violations = validate(CONTRACT, {**GOOD, "id": True})
        self.assertEqual([v.rule for v in violations], ["type"])

    def test_all_violations_are_collected(self):
        payload = {"id": 0, "email": "not-an-email", "role": "owner", "extra": 1}
        rules = {v.rule for v in validate(CONTRACT, payload)}
        self.assertEqual(rules, {"minimum", "format", "enum", "additional_properties"})

    def test_nested_and_array_item_paths(self):
        payload = {**GOOD, "tags": ["ok", 5], "profile": {"name": "A"}}
        paths = [v.path for v in validate(CONTRACT, payload)]
        self.assertIn("$.tags[1]", paths)
        self.assertIn("$.profile.name", paths)

    def test_pattern_and_length_rules(self):
        contract = {"type": "string", "pattern": "^QA-", "max_length": 6}
        self.assertEqual(validate(contract, "QA-123"), [])
        self.assertEqual(len(validate(contract, "XX-123456")), 2)

    def test_uuid_and_date_formats(self):
        self.assertEqual(
            validate({"type": "string", "format": "uuid"},
                     "123e4567-e89b-12d3-a456-426614174000"), [])
        self.assertEqual(len(validate({"type": "string", "format": "date"}, "29-12-2026")), 1)


class CliTests(unittest.TestCase):
    def _run(self, response):
        with tempfile.TemporaryDirectory() as tmp:
            contract = Path(tmp) / "contract.json"
            resp = Path(tmp) / "response.json"
            contract.write_text(json.dumps(CONTRACT), encoding="utf-8")
            resp.write_text(json.dumps(response), encoding="utf-8")
            return main(["validate", str(contract), str(resp), "--format", "json"])

    def test_cli_exit_zero_on_pass(self):
        self.assertEqual(self._run(GOOD), 0)

    def test_cli_exit_one_on_violation(self):
        self.assertEqual(self._run({"id": "x"}), 1)

    def test_cli_exit_two_on_missing_file(self):
        self.assertEqual(main(["validate", "nope.json", "also-nope.json"]), 2)


if __name__ == "__main__":
    unittest.main()
