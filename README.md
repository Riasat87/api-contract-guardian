# API Contract Guardian

A small tool I wrote for API testing. When I test an endpoint in Postman, the
status code can be 200 and the response can still be wrong — a field renamed,
an id coming back as a string, a new field nobody expected. Checking that by
eye gets old fast, so this compares a JSON response against a contract file
and lists everything that does not match.

## Usage

```bash
git clone https://github.com/Riasat87/api-contract-guardian.git
cd api-contract-guardian

PYTHONPATH=src python -m api_contract_guardian validate \
  examples/user-contract.json examples/user-response.json
```

That one passes. The broken example shows what a failure looks like:

```bash
PYTHONPATH=src python -m api_contract_guardian validate \
  examples/user-contract.json examples/user-response-broken.json
```

```
FAIL: 5 contract violation(s) found:
  $.internal_debug  [additional_properties] expected no extra fields, got unexpected field
  $.id  [type] expected integer, got string ("42")
  $.email  [format] expected email, got string ("qa.tester.example.com")
  $.role  [enum] expected one of ['admin', 'tester', 'viewer'], got string ("superuser")
  $.created_at  [format] expected date-time, got string ("yesterday")
```

It reports all problems in one run instead of stopping at the first one.
Exit code is 0 when the response matches, 1 when it does not, and 2 if a
file cannot be read, so it can sit in a CI pipeline as a gate. Reports can
also be printed as JSON or Markdown with `--format`.

## Writing a contract

```json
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
```

Supported checks: `type`, `required`, `properties`,
`additional_properties`, `items` for arrays, `enum`, `minimum`/`maximum`,
`min_length`/`max_length`, `min_items`/`max_items`, `pattern`, and the
formats `email`, `uuid`, `date` and `date-time`. Objects and arrays can be
nested as deep as the response goes.

One bug I caught while writing the tests: in Python, `True` counts as an
integer because bool is a subclass of int. So a response with `"id": true`
would have passed an integer check. The validator rejects booleans for
integer and number fields, and there is a test for it.

## Tests

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

No dependencies, Python 3.10 or newer. `pip install -e .` also works if you
want the `api-contract-guardian` command on your path.

## Limitations

This is not a full JSON Schema implementation. It covers the checks I
actually use in API testing; things like `oneOf` and `$ref` are not
supported yet.

MIT license.

I write about API testing at [QA Developer Daily](https://qadeveloperdaily.com/) — the [Postman login API guide](https://qadeveloperdaily.com/articles/postman-login-api-testing) covers the manual side of the checks this tool automates.
