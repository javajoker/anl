"""
M2 Acceptance Test Suite for prototype/compiler (RFC-0003, RFC-0006).
Compiles real native machine-code binaries using local `rustc` and executes them.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

PROTOTYPE_DIR = Path(__file__).resolve().parents[2]
for sub in ("core", "compiler"):
    p = str(PROTOTYPE_DIR / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from yaanl_compiler import (  # noqa: E402
    BUNDLE_VERSION,
    CarrierProvenance,
    CarrierRejectError,
    FunctionCarrier,
    HallucinationDriftError,
    Hit,
    LoweringError,
    Miss,
    OverlayChain,
    Reject,
    VerifyCascade,
    build_tier_a_bundle,
)
from yaanl_compiler.cli import main as compiler_cli  # noqa: E402

EXAMPLES = PROTOTYPE_DIR / "core" / "examples"


def test_scenario1_tier_a_real_rustc_native_build_and_execute(tmp_path: Path) -> None:
    src = (EXAMPLES / "scenario1_pricing.yaanl").read_text(encoding="utf-8")
    out = build_tier_a_bundle(src, tmp_path / "build1", build_mode="release")

    assert out.rust_source_path.exists()
    assert out.binary_path.exists()
    assert out.manifest_path.exists()

    # Validate yaanl.bundle/v1 Dual-Axis Manifest
    m = out.manifest
    assert m["bundle_version"] == BUNDLE_VERSION
    assert m["build_mode"] == "release"
    assert m["program_axis"]["unit_id"] == "pricing.calc_discount@1.0.0"
    assert m["program_axis"]["tier"] == "A"
    assert m["program_axis"]["logical_hash"].startswith("sha256:")
    assert m["target_axis"]["base_model_weight_hash"] is None
    assert m["target_axis"]["inference_engine"]["name"] == "native"
    assert m["target_axis"]["inference_engine"]["core_determinism_grade"] == "D0"
    assert m["verification_certificate"]["external_ai_runtime_dependencies"] == 0

    # Execute standalone native binary directly (zero AI runtime!)
    r_vip = subprocess.run([str(out.binary_path), "100.0", "true"], check=True, capture_output=True, text=True)
    assert float(r_vip.stdout.strip()) == pytest.approx(90.0)

    r_std = subprocess.run([str(out.binary_path), "100.0", "false"], check=True, capture_output=True, text=True)
    assert float(r_std.stdout.strip()) == pytest.approx(100.0)

    # Contract enforcement at runtime entry (amount > 0.0)
    r_bad = subprocess.run([str(out.binary_path), "-5.0", "true"], capture_output=True, text=True)
    assert r_bad.returncode == 1
    assert "ContractViolation:in_amount" in r_bad.stderr

    # Comment-only edit preserves program_axis logical_hash
    src_edited = src.replace("10% VIP discount", "modified human doc comment")
    out2 = build_tier_a_bundle(src_edited, tmp_path / "build2", build_mode="dev")
    assert out2.manifest["program_axis"]["logical_hash"] == m["program_axis"]["logical_hash"]
    assert out2.manifest["program_axis"]["spec_hash"] == m["program_axis"]["spec_hash"]


def test_tier_a_structured_par_join_native_execution(tmp_path: Path) -> None:
    par_src = """
    unit "conc.native_par@1.0.0"
    domain pure tier A

    types {
      record Pair { a: Int64, b: Int64 };
    }

    spec {
      in  x : Int64;
      out p : Pair;
    }

    impl {
      n1: Pair = par {
        b1: Int64 = add(x, 1);
        b2: Int64 = mul(x, 2);
      } join (b1, b2) => record.Pair { a: b1, b: b2 };
      return n1;
    }
    """
    out = build_tier_a_bundle(par_src, tmp_path / "par_build", build_mode="release")
    r = subprocess.run([str(out.binary_path), "21"], check=True, capture_output=True, text=True)
    assert r.stdout.strip() == "Pair { a: 22, b: 42 }"


def test_non_tier_a_unit_rejected_from_pure_native_degeneration(tmp_path: Path) -> None:
    src = (EXAMPLES / "scenario2_risk.yaanl").read_text(encoding="utf-8")
    with pytest.raises(LoweringError, match="Tier A native lowering requires 'domain pure tier A'"):
        build_tier_a_bundle(src, tmp_path / "risk_build")


def test_overlay_chain_strict_precedence_and_short_circuit() -> None:
    calls: list[str] = []

    p_l1 = CarrierProvenance("rule.hotfix", "L1_HARDCODE", "sha256:l1")
    p_l2 = CarrierProvenance("kg.patch", "L2_KG_OVERLAY", "sha256:l2")
    p_l3 = CarrierProvenance("lora.major_v1", "L3_SUBMATRIX", "sha256:l3")

    def l1_fn(order: dict, prov: CarrierProvenance):
        calls.append("L1")
        if order["region"] == "SANCTIONED":
            return Reject("E_SANCTIONED", "blocked by L1 hotfix", prov)
        if order["vip_override"]:
            return Hit("APPROVE_L1", 1.0, prov)
        return Miss("not_in_l1", prov)

    def l2_fn(order: dict, prov: CarrierProvenance):
        calls.append("L2")
        if order["region"] == "EU_NEW_RULE":
            return Hit("HOLD_L2", 0.99, prov)
        return Miss("not_in_l2", prov)

    def l3_fn(order: dict, prov: CarrierProvenance):
        calls.append("L3")
        return Hit("APPROVE_L3_MAJOR", 0.92, prov)

    # Register intentionally out of order -> OverlayChain must sort to L1 > L2 > L3
    chain = OverlayChain(
        [
            FunctionCarrier(p_l3, l3_fn),
            FunctionCarrier(p_l1, l1_fn),
            FunctionCarrier(p_l2, l2_fn),
        ]
    )

    # 1. L1 Hit short-circuits L2 and L3
    calls.clear()
    hit, visited = chain.execute({"region": "US", "vip_override": True})
    assert hit.value == "APPROVE_L1"
    assert calls == ["L1"]
    assert len(visited) == 1

    # 2. L1 Reject immediately halts fallthrough (L3 stale major weights never called)
    calls.clear()
    with pytest.raises(CarrierRejectError) as exc_info:
        chain.execute({"region": "SANCTIONED", "vip_override": False})
    assert exc_info.value.code == "E_SANCTIONED"
    assert calls == ["L1"]

    # 3. L2 KG hotfix overrides L3 major weights
    calls.clear()
    hit2, _ = chain.execute({"region": "EU_NEW_RULE", "vip_override": False})
    assert hit2.value == "HOLD_L2"
    assert calls == ["L1", "L2"]

    # 4. Normal input misses L1/L2 and executes compact L3 major carrier
    calls.clear()
    hit3, _ = chain.execute({"region": "US", "vip_override": False})
    assert hit3.value == "APPROVE_L3_MAJOR"
    assert calls == ["L1", "L2", "L3"]


def test_verify_cascade_gray_zone_and_drift_detection() -> None:
    p_l3 = CarrierProvenance("submodel.v1", "L3_SUBMATRIX", "sha256:l3")
    p_l4 = CarrierProvenance("base.verifier", "L4_BASE_MODEL", "sha256:l4")

    l3 = FunctionCarrier(p_l3, lambda x, prov: Hit(x["l3_val"], x["l3_conf"], prov))
    l4 = FunctionCarrier(p_l4, lambda x, prov: Hit(x["l4_val"], 0.99, prov))

    cascade = VerifyCascade(l3, l4, gray_zone=(0.65, 0.85))

    # High confidence -> skips L4 verifier
    res, verified = cascade.execute({"l3_val": "Approve", "l3_conf": 0.95, "l4_val": "Hold"})
    assert res.value == "Approve"
    assert verified is False

    # Gray zone + agreement -> passes with verified=True
    res2, verified2 = cascade.execute({"l3_val": "Hold", "l3_conf": 0.72, "l4_val": "Hold"})
    assert res2.value == "Hold"
    assert verified2 is True

    # Gray zone + disagreement -> raises HallucinationDriftError
    with pytest.raises(HallucinationDriftError):
        cascade.execute({"l3_val": "Approve", "l3_conf": 0.72, "l4_val": "Hold"})


def test_compiler_cli_build(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    rc = compiler_cli(["build", str(EXAMPLES / "scenario1_pricing.yaanl"), "--out", str(tmp_path / "cli_out")])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "BUILT"
    assert Path(payload["binary"]).exists()
