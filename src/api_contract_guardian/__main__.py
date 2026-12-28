"""Allow ``python -m api_contract_guardian``."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
