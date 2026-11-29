"""
CLI Entry Point for YAANL Compiler Prototype (M2): build (Tier A -> Rust -> native binary + yaanl.bundle/v1).
Status: PROTOTYPE (subject to rewrite).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .bundler import build_tier_a_bundle
from .rust_lowering import LoweringError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="yaanl-compiler", description="YAANL Hybrid AOT Compiler Prototype (RFC-0003)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build", help="Compile a Tier A .yaanl unit to standalone native binary + yaanl.bundle/v1")
    b.add_argument("file", type=Path, help="Path to .yaanl source file")
    b.add_argument("--out", type=Path, required=True, help="Output directory for .rs, binary, and .yaanlb.json")
    b.add_argument("--mode", choices=("dev", "hotfix", "release"), default="release")

    args = parser.parse_args(argv)
    if args.cmd == "build":
        src = args.file.read_text(encoding="utf-8")
        try:
            res = build_tier_a_bundle(src, args.out, build_mode=args.mode)
        except LoweringError as exc:
            print(json.dumps({"status": "FAILED", "error": str(exc)}, indent=2, ensure_ascii=False))
            return 1
        print(
            json.dumps(
                {
                    "status": "BUILT",
                    "rust_source": str(res.rust_source_path),
                    "binary": str(res.binary_path),
                    "manifest": str(res.manifest_path),
                    "target_fingerprint": res.manifest["target_axis"]["target_fingerprint"],
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
