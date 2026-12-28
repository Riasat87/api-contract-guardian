# API Contract Guardian

[![CI](https://github.com/Riasat87/api-contract-guardian/actions/workflows/ci.yml/badge.svg)](https://github.com/Riasat87/api-contract-guardian/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)

Catch breaking API changes before your users do. **API Contract Guardian**
validates a JSON API response against a small, readable contract file and
reports **every** violation in one run — with the exact JSON path, the rule
that failed, and what was expected vs. received.

Built for QA engineers who test APIs with Postman/REST and want a fast,
dependency-free contract check that also works as a CI gate.

## Why this project

- **All violations at once** — no fix-one, re-run, fix-next loop.
- **Exact locations** — `$.profile.name`, `$.tags[1]`, never a vague "invalid".
- **Zero dependencies** — Python standard library only, runs anywhere.
- **CI ready** — exit code `0` pass, `1` violations, `2` unreadable input.
- **Three report formats** — text for humans, JSON for tools, Markdown for PRs.

## Quick start

```bash
git clone https://github.com/Riasat87/api-contract-guardian.git
cd api-contract-guardian

# No install needed:
PYTHONPATH=src python -m api_contract_guardian validate \
  examples/user-contract.json examples/user-response.json
# PASS: response matches the contract (0 violations).
```

Try the intentionally broken response:

```bash
PYTHONPATH=src python -m api_contract_guardian validate \
  examples/user-contract.json examples/user-response-broken.json
```

```text
FAIL: 5 contract violation(s) found:
  $.internal_debug  [additional_properties] expected no extra fields, got unexpected field
  $.id  [type] expected integer, got string ("42")
  $.email  [format] expected email, got string ("qa.tester.example.com")
  $.role  [enum] expected one of ['admin', 'tester', 'viewer'], got string ("superuser")
  $.created_at  [format] expected date-time, got string ("yesterday")
```

Optional install (adds the `api-contract-guardian` command):

```bash
pip install -e .
api-contract-guardian validate contract.json response.json --format markdown
```

## Contract format

| Rule | Applies to | Meaning |
| --- | --- | --- |
| `type` | any | `string`, `integer`, `number`, `boolean`, `object`, `array`, `null`, `any` |
| `required` | object | Fields that must be present |
| `properties` | object | Per-field contracts (nesting supported) |
| `additional_properties` | object | `false` rejects unexpected fields |
| `items` | array | Contract applied to every element |
| `enum` | any | Value must be one of the listed values |
| `minimum` / `maximum` | number | Inclusive numeric bounds |
| `min_length` / `max_length` | string | Length bounds |
| `pattern` | string | Regular expression the value must match |
| `format` | string | `email`, `uuid`, `date`, or `date-time` |
| `min_items` / `max_items` | array | Array size bounds |

A subtle correctness detail: in Python `True` is an instance of `int`, so a
naive validator accepts `true` where an integer ID is expected. This tool
explicitly rejects booleans for `integer`/`number` — covered by a test.

## Use it in CI

```yaml
- name: Check API contract
  run: |
    PYTHONPATH=src python -m api_contract_guardian validate \
      contracts/user-contract.json build/user-response.json --format markdown \
      --output contract-report.md
```

The step fails the build automatically when the contract is broken.

## Run the tests

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

## Project structure

```text
src/api_contract_guardian/
  validator.py   # pure validation engine + report renderers
  cli.py         # argparse CLI with CI-friendly exit codes
tests/           # unittest suite (also runs under pytest)
examples/        # contract + passing/failing sample responses
```

## Author

**Riasat Ali** — SQA Automation / Associate QA Engineer
(Selenium, Appium, Postman/REST, JMeter).
GitHub: [@Riasat87](https://github.com/Riasat87) ·
LinkedIn: [riasat-nazir](https://www.linkedin.com/in/riasat-nazir)

## License

MIT — see [LICENSE](LICENSE).
