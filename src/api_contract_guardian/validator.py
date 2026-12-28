"""Core contract validation logic.

A contract is a plain JSON document describing the shape an API response
must keep. Example::

    {
      "type": "object",
      "required": ["id", "email"],
      "additional_properties": false,
      "properties": {
        "id": {"type": "integer", "minimum": 1},
        "email": {"type": "string", "format": "email"},
        "role": {"type": "string", "enum": ["admin", "tester", "viewer"]}
      }
    }

Supported rules: ``type`` (string, integer, number, boolean, object,
array, null, any), ``required``, ``properties``,
``additional_properties``, ``items``, ``enum``, ``minimum``,
``maximum``, ``min_length``, ``max_length``, ``min_items``,
``max_items``, ``pattern`` and ``format`` (email, uuid, date,
date-time). Every violation is collected, so one run shows all breaking
changes instead of stopping at the first one.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import asdict, dataclass
from datetime import date, datetime
from typing import Any

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

TYPE_CHECKS: dict[str, Any] = {
    # bool is a subclass of int in Python, so it must be excluded
    # explicitly or True would pass as the integer 1.
    "string": lambda v: isinstance(v, str),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "null": lambda v: v is None,
    "any": lambda v: True,
}


@dataclass(frozen=True)
class Violation:
    """One contract violation, located by a JSON path such as $.user.id."""

    path: str
    rule: str
    expected: str
    actual: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


def _describe(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return f"boolean ({value})"
    if isinstance(value, str):
        preview = value if len(value) <= 40 else value[:37] + "..."
        return f'string ("{preview}")'
    if isinstance(value, (int, float)):
        return f"number ({value})"
    if isinstance(value, list):
        return f"array ({len(value)} items)"
    if isinstance(value, dict):
        return f"object ({len(value)} fields)"
    return type(value).__name__


def _check_format(fmt: str, value: str) -> bool:
    if fmt == "email":
        return bool(EMAIL_RE.match(value))
    if fmt == "uuid":
        try:
            uuid.UUID(value)
        except (ValueError, AttributeError, TypeError):
            return False
        return True
    if fmt == "date":
        try:
            date.fromisoformat(value)
        except ValueError:
            return False
        return True
    if fmt == "date-time":
        try:
            datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return False
        return True
    return True  # Unknown formats are ignored, never guessed.


def validate(contract: dict[str, Any], payload: Any, path: str = "$") -> list[Violation]:
    """Return every violation of ``contract`` found in ``payload``."""
    violations: list[Violation] = []
    if not isinstance(contract, dict):
        return [Violation(path, "contract", "contract object", _describe(contract))]

    expected_type = contract.get("type", "any")
    checker = TYPE_CHECKS.get(str(expected_type))
    if checker is None:
        return [Violation(path, "contract", "known type", f'unknown type "{expected_type}"')]
    if not checker(payload):
        return [Violation(path, "type", str(expected_type), _describe(payload))]

    if "enum" in contract and payload not in contract["enum"]:
        violations.append(
            Violation(path, "enum", f"one of {contract['enum']}", _describe(payload))
        )

    if isinstance(payload, (int, float)) and not isinstance(payload, bool):
        if "minimum" in contract and payload < contract["minimum"]:
            violations.append(
                Violation(path, "minimum", f">= {contract['minimum']}", _describe(payload))
            )
        if "maximum" in contract and payload > contract["maximum"]:
            violations.append(
                Violation(path, "maximum", f"<= {contract['maximum']}", _describe(payload))
            )

    if isinstance(payload, str):
        if "min_length" in contract and len(payload) < contract["min_length"]:
            violations.append(
                Violation(
                    path, "min_length", f"length >= {contract['min_length']}",
                    f"length {len(payload)}",
                )
            )
        if "max_length" in contract and len(payload) > contract["max_length"]:
            violations.append(
                Violation(
                    path, "max_length", f"length <= {contract['max_length']}",
                    f"length {len(payload)}",
                )
            )
        if "pattern" in contract and not re.search(contract["pattern"], payload):
            violations.append(
                Violation(path, "pattern", f"match /{contract['pattern']}/", _describe(payload))
            )
        if "format" in contract and not _check_format(str(contract["format"]), payload):
            violations.append(
                Violation(path, "format", str(contract["format"]), _describe(payload))
            )

    if isinstance(payload, list):
        if "min_items" in contract and len(payload) < contract["min_items"]:
            violations.append(
                Violation(
                    path, "min_items", f">= {contract['min_items']} items",
                    f"{len(payload)} items",
                )
            )
        if "max_items" in contract and len(payload) > contract["max_items"]:
            violations.append(
                Violation(
                    path, "max_items", f"<= {contract['max_items']} items",
                    f"{len(payload)} items",
                )
            )
        item_contract = contract.get("items")
        if isinstance(item_contract, dict):
            for index, item in enumerate(payload):
                violations.extend(validate(item_contract, item, f"{path}[{index}]"))

    if isinstance(payload, dict):
        properties = contract.get("properties", {})
        if not isinstance(properties, dict):
            properties = {}
        for field in contract.get("required", []):
            if field not in payload:
                violations.append(
                    Violation(f"{path}.{field}", "required", "field present", "missing")
                )
        if contract.get("additional_properties") is False:
            for field in payload:
                if field not in properties:
                    violations.append(
                        Violation(
                            f"{path}.{field}", "additional_properties",
                            "no extra fields", "unexpected field",
                        )
                    )
        for field, field_contract in properties.items():
            if field in payload and isinstance(field_contract, dict):
                violations.extend(validate(field_contract, payload[field], f"{path}.{field}"))

    return violations


def render_text(violations: list[Violation]) -> str:
    if not violations:
        return "PASS: response matches the contract (0 violations)."
    lines = [f"FAIL: {len(violations)} contract violation(s) found:"]
    for v in violations:
        lines.append(f"  {v.path}  [{v.rule}] expected {v.expected}, got {v.actual}")
    return "\n".join(lines)


def render_markdown(violations: list[Violation]) -> str:
    if not violations:
        return "**PASS** — response matches the contract (0 violations).\n"
    lines = [
        f"**FAIL** — {len(violations)} contract violation(s):",
        "",
        "| Path | Rule | Expected | Actual |",
        "| --- | --- | --- | --- |",
    ]
    for v in violations:
        lines.append(f"| `{v.path}` | {v.rule} | {v.expected} | {v.actual} |")
    return "\n".join(lines) + "\n"
