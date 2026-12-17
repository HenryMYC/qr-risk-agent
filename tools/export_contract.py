"""Export only the QR endpoint, with the same schemas served by FastAPI."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "contracts/qr.openapi.json"


def document():
    from fastapi.openapi.utils import get_openapi

    from app.api.routes import router

    routes = [route for route in router.routes if route.path == "/api/analyze-qr"]
    if len(routes) != 1:
        raise ValueError("Expected a single QR endpoint")
    return get_openapi(title="QR Risk Agent", version="2.0.0", routes=routes)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail on drift, without writing")
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT / "backend"))
    rendered = json.dumps(document(), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != rendered:
            print("Contract drift. Run python tools/export_contract.py and regenerate TypeScript.", file=sys.stderr)
            return 1
    else:
        OUTPUT.write_text(rendered, encoding="utf-8")
    print("QR OpenAPI OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
