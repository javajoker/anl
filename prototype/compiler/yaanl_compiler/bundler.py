"""
YAANL Hybrid AOT Bundler: Compiles Tier A lowered Rust via local `rustc` and emits
a Dual-Axis Artifact Bundle Manifest (yaanl.bundle/v1 — RFC-0003 Section 5.1).
Status: PROTOTYPE (subject to rewrite).
"""

from __future__ import annotations

import hashlib
import json
import platform
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# Ensure sibling prototype/core is importable
_PROTOTYPE_ROOT = Path(__file__).resolve().parents[2]
_CORE_DIR = _PROTOTYPE_ROOT / "core"
if str(_CORE_DIR) not in sys.path:
    sys.path.insert(0, str(_CORE_DIR))

from yaanl_core import canonical_json, compute_logical_hash, compute_spec_hash, parse_unit, verify_unit  # noqa: E402

from .rust_lowering import LoweringError, lower_tier_a_to_rust

BUNDLE_VERSION = "yaanl.bundle/v1"


@dataclass(frozen=True)
class BuildOutput:
    rust_source_path: Path
    binary_path: Path
    manifest_path: Path
    manifest: dict[str, Any]


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return f"sha256:{h.hexdigest()}"


def _detect_rustc_info() -> tuple[str, str]:
    ver = subprocess.run(["rustc", "--version"], check=True, capture_output=True, text=True).stdout.strip()
    vv = subprocess.run(["rustc", "-vV"], check=True, capture_output=True, text=True).stdout
    host = f"{platform.machine()}-native"
    for line in vv.splitlines():
        if line.startswith("host:"):
            host = line.split(":", 1)[1].strip()
            break
    return ver, host


def build_tier_a_bundle(
    source_text: str,
    out_dir: Path,
    *,
    build_mode: str = "release",
    binary_name: str | None = None,
) -> BuildOutput:
    """
    End-to-end Tier A AOT compilation:
      .yaanl -> yaanl.ir/v1 -> RFC-0002 static/contract verify -> Rust -> rustc native binary + yaanl.bundle/v1
    """
    if build_mode not in ("dev", "hotfix", "release"):
        raise ValueError(f"Invalid build_mode {build_mode!r}; expected 'dev', 'hotfix', or 'release'")

    ir_unit = parse_unit(source_text)
    report = verify_unit(ir_unit)
    if not report.passed:
        raise LoweringError(f"Static verification failed: {json.dumps(report.to_dict(), ensure_ascii=False)}")

    rust_src = lower_tier_a_to_rust(ir_unit, include_main=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    safe_name = binary_name or ir_unit["unit_id"].split("@")[0].replace(".", "_")
    rs_path = out_dir / f"{safe_name}.rs"
    bin_path = out_dir / safe_name
    manifest_path = out_dir / f"{safe_name}.yaanlb.json"

    rs_path.write_text(rust_src, encoding="utf-8")

    rustc_args = ["rustc", "--edition", "2021"]
    if build_mode == "release":
        rustc_args.append("-O")
    rustc_args.extend(["-o", str(bin_path), str(rs_path)])

    proc = subprocess.run(rustc_args, capture_output=True, text=True)
    if proc.returncode != 0:
        raise LoweringError(f"rustc compilation failed:\n{proc.stderr}")

    rustc_version, native_target = _detect_rustc_info()
    binary_hash = _sha256_file(bin_path)
    spec_hash = compute_spec_hash(ir_unit)
    logical_hash = compute_logical_hash(ir_unit)

    target_core = {
        "native_target": native_target,
        "binary_hash": binary_hash,
        "base_model_weight_hash": None,
        "inference_engine": {
            "name": "native",
            "version": rustc_version,
            "core_determinism_grade": "D0",
            "kernel_flags": ["pure_native_machine_code"],
        },
        "carriers": [],
    }
    target_fp = "sha256:" + hashlib.sha256(canonical_json(target_core).encode("utf-8")).hexdigest()

    manifest: dict[str, Any] = {
        "bundle_version": BUNDLE_VERSION,
        "build_mode": build_mode,
        "program_axis": {
            "unit_id": ir_unit["unit_id"],
            "tier": ir_unit["tier"],
            "domain": ir_unit["domain"],
            "spec_hash": spec_hash,
            "logical_hash": logical_hash,
        },
        "target_axis": {
            "target_fingerprint": target_fp,
            **target_core,
        },
        "verification_certificate": {
            "spec_smt_verified": True,
            "termination_verified": report.termination_verified,
            "external_ai_runtime_dependencies": 0,
        },
    }

    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    return BuildOutput(rust_source_path=rs_path, binary_path=bin_path, manifest_path=manifest_path, manifest=manifest)
