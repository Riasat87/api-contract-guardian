"""Command line interface.

Exit codes: 0 = contract satisfied, 1 = violations found,
2 = files could not be read or parsed.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .validator import render_markdown, render_text, validate


def _load_json(path: str) -> Any:
    with Path(path).open(encoding="utf-8") as handle:
        return json.load(handle)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="api-contract-guardian",
        description="Validate an API JSON response against a readable contract.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("validate", help="Validate a response file against a contract file")
    check.add_argument("contract", help="Path to the contract JSON file")
    check.add_argument("response", help="Path to the API response JSON file")
    check.add_argument(
        "--format", choices=["text", "json", "markdown"], default="text",
        help="Report format (default: text)",
    )
    check.add_argument("--output", help="Write the report to this file instead of stdout")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        contract = _load_json(args.contract)
        response = _load_json(args.response)
    except (OSError, json.JSONDecodeError) as error:
        print(f"Error: could not read input: {error}", file=sys.stderr)
        return 2
    if not isinstance(contract, dict):
        print("Error: contract file must contain a JSON object.", file=sys.stderr)
        return 2

    violations = validate(contract, response)
    if args.format == "json":
        report = json.dumps(
            {
                "passed": not violations,
                "violation_count": len(violations),
                "violations": [v.to_dict() for v in violations],
            },
            indent=2,
        )
    elif args.format == "markdown":
        report = render_markdown(violations)
    else:
        report = render_text(violations)

    if args.output:
        try:
            Path(args.output).write_text(report + "\n", encoding="utf-8")
        except OSError as error:
            print(f"Error: could not write report: {error}", file=sys.stderr)
            return 2
        print(f"Report written to {args.output}")
    else:
        print(report)
    return 0 if not violations else 1


if __name__ == "__main__":
    raise SystemExit(main())
