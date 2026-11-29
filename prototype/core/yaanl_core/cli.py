"""
CLI Entry Point for YAANL Core Prototype (M1): parse | format | hash | verify.
Status: PROTOTYPE (subject to rewrite).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .checker import verify_unit
from .diagnostics import YAANLParseError
from .ir import compute_logical_hash, compute_spec_hash
from .parser import parse_source
from .printer import print_unit


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="yaanl", description="YAANL Core Prototype CLI (RFC-0002 v1.2)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("parse", "format", "hash", "verify"):
        p = sub.add_parser(name)
        p.add_argument("file", type=Path, help="Path to .yaanl source file")

    args = parser.parse_args(argv)
    source = args.file.read_text(encoding="utf-8")

    try:
        units = parse_source(source)
    except YAANLParseError as exc:
        print(json.dumps(exc.diagnostic.to_dict(), indent=2, ensure_ascii=False))
        return 1

    if args.cmd == "parse":
        out = units[0] if len(units) == 1 else units
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0

    if args.cmd == "format":
        print("\n".join(print_unit(u) for u in units), end="")
        return 0

    if args.cmd == "hash":
        payload = [
            {
                "unit_id": u["unit_id"],
                "spec_hash": compute_spec_hash(u),
                "logical_hash": compute_logical_hash(u),
            }
            for u in units
        ]
        print(json.dumps(payload[0] if len(payload) == 1 else payload, indent=2, ensure_ascii=False))
        return 0

    if args.cmd == "verify":
        reports = [verify_unit(u) for u in units]
        ok = all(r.passed for r in reports)
        out = reports[0].to_dict() if len(reports) == 1 else [r.to_dict() for r in reports]
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0 if ok else 1

    return 2


if __name__ == "__main__":
    sys.exit(main())
