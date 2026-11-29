"""
M4 Acceptance Test Suite for prototype/interface (RFC-0005) + Full 4-Layer End-to-End Integration.
Validates Engineering Handoff Gate, Record-and-Replay ToolRef Stubs, Human Multi-Modal Debug
Path A & Path B (including real rustc rebuild), and Self-Driving ESCALATE_TO_ALIGNMENT Guardrail.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

PROTOTYPE_DIR = Path(__file__).resolve().parents[2]
for _sub in ("core", "compiler", "stdlib", "interface"):
    _p = str(PROTOTYPE_DIR / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from yaanl_compiler import build_tier_a_bundle  # noqa: E402
from yaanl_interface import (  # noqa: E402
    DebugFeedbackEnvelope,
    EngineeringHandoffGate,
    HandoffEnvelope,
    HumanDebugWorkflow,
    IORecordingLog,
    RecordReplayToolStub,
    ReplayMissingRecordError,
    SelfDrivingController,
)
from yaanl_stdlib import (  # noqa: E402
    ProvenanceRecord,
    RuntimeEventBus,
    StateFrame,
    TraceRecorder,
)

EXAMPLES = PROTOTYPE_DIR / "core" / "examples"


def test_handoff_gate_holes_rejection_and_provenance() -> None:
    gate = EngineeringHandoffGate()
    valid_src = (EXAMPLES / "scenario1_pricing.yaanl").read_text(encoding="utf-8")

    # 1. Unresolved Typed Holes stay in Layer 4A (NEEDS_ALIGNMENT)
    r_holes = gate.validate_code_handoff(
        HandoffEnvelope(
            handoff_kind="SPEC_UPDATE",
            source_modality="natural_language",
            alignment_model="frontier-v1",
            raw_source_snapshot="give VIP customers a discount",
            payload=valid_src,
            unresolved_holes=("discount_rate_unspecified",),
        )
    )
    assert r_holes.status == "NEEDS_ALIGNMENT"
    assert r_holes.unresolved_holes == ("discount_rate_unspecified",)

    # 2. Malformed syntax rejected with yaanl.diag/v1
    r_bad_syn = gate.validate_code_handoff(
        HandoffEnvelope(
            handoff_kind="FULL_UNIT",
            source_modality="natural_language",
            alignment_model="frontier-v1",
            raw_source_snapshot="broken code",
            payload='unit "bad" domain pure tier A',
        )
    )
    assert r_bad_syn.status == "REJECTED"
    assert r_bad_syn.diagnostics[0]["schema"] == "yaanl.diag/v1"

    # 3. Valid unit passes and attaches INTERFACE_ALIGNMENT provenance
    r_ok = gate.validate_code_handoff(
        HandoffEnvelope(
            handoff_kind="FULL_UNIT",
            source_modality="natural_language",
            alignment_model="frontier-v1",
            raw_source_snapshot="VIP gets 10% discount, amount > 0",
            payload=valid_src,
        )
    )
    assert r_ok.status == "ACCEPTED"
    assert r_ok.provenance is not None
    assert r_ok.provenance.domain == "INTERFACE_ALIGNMENT"
    assert r_ok.provenance.anchor["unit_id"] == "pricing.calc_discount@1.0.0"
    assert r_ok.provenance.anchor["source_snapshot_hash"].startswith("sha256:")


def test_scenario8_record_and_replay_tool_stub_zero_side_effects() -> None:
    log = IORecordingLog()
    live_calls = 0
    fx_rate = 7.10

    def live_fx_api(req: dict) -> dict:
        nonlocal live_calls
        live_calls += 1
        return {"pair": req["pair"], "rate": fx_rate, "call_no": live_calls}

    stub = RecordReplayToolStub("mcp://fx.quote", live_fx_api, log, mode="record")

    # Live run records response
    r1 = stub.invoke({"pair": "USD/CNY"})
    assert r1 == {"pair": "USD/CNY", "rate": 7.10, "call_no": 1}
    assert live_calls == 1

    # World changes (live FX moves to 7.35), switch stub to default replay mode
    fx_rate = 7.35
    stub.mode = "replay"
    r_replay = stub.invoke({"pair": "USD/CNY"})
    assert r_replay == {"pair": "USD/CNY", "rate": 7.10, "call_no": 1}
    assert live_calls == 1  # ZERO repeated external calls!

    # Unknown request during replay fails explicitly rather than leaking live call
    with pytest.raises(ReplayMissingRecordError):
        stub.invoke({"pair": "EUR/USD"})
    assert live_calls == 1

    # Explicit --live-io mode hits real live endpoint
    stub.mode = "live_io"
    r_live = stub.invoke({"pair": "USD/CNY"})
    assert r_live == {"pair": "USD/CNY", "rate": 7.35, "call_no": 2}
    assert live_calls == 2


def test_human_multimodal_debug_path_a_and_path_b_full_4layer_loop(tmp_path: Path) -> None:
    # Build original D0 trace via Layer 3 stdlib
    bus = RuntimeEventBus()
    rec = TraceRecorder("tr_prod_99", "sha256:bundle_v1", determinism_grade="D0", event_bus=bus)
    prov = ProvenanceRecord(domain="CARRIER_FIDELITY", anchor={"layer": "L3_SUBMATRIX", "hash": "sha256:l3"})
    f1 = StateFrame({"action": "Hold", "score": 0.85}, "cas://tensors/t1", "cas://kv/k1", "sha256:fp", prov)
    f2 = StateFrame({"status": "Blocked"}, "cas://tensors/t2", "cas://kv/k2", "sha256:fp", prov)
    rec.record_infer("risk@1.0.0", "n4", {"order": "o1"}, f1)
    rec.record_seam("risk@1.0.0", "n5", "s_review_1", f1, mode="InterventionGate")
    rec.record_infer("risk@1.0.0", "n8", f1.value, f2)
    orig_trace = rec.finalize()

    feedback = DebugFeedbackEnvelope(
        trace_id=orig_trace.trace_id,
        seam_id="s_review_1",
        logical_seq=2,
        bundle_fingerprint=orig_trace.bundle_fingerprint,
        provenance=prov,
        human_modality="multimodal_doc",
        human_instruction="VIP overseas order > $5000 should route to FastManualReview, not Hold (see attached policy table).",
    )
    wf = HumanDebugWorkflow()

    # Path A: Invalid patch rejected at Handoff Gate
    bad_handoff, bad_int = wf.run_path_a_ephemeral_override(
        orig_trace,
        feedback,
        align_to_patch=lambda fb: {"action": "InvalidAction"},
        schema_validator=lambda p: (p.get("action") in ("Approve", "Hold", "FastManualReview"), "invalid action"),
    )
    assert bad_handoff.status == "REJECTED"
    assert bad_int is None

    # Path A: Valid ephemeral override forks immutable trace branch & invalidates stale KV-Cache
    ok_handoff, forked = wf.run_path_a_ephemeral_override(
        orig_trace,
        feedback,
        align_to_patch=lambda fb: {"action": "FastManualReview", "score": 0.50},
        schema_validator=lambda p: (p.get("action") in ("Approve", "Hold", "FastManualReview"), None),
        downstream_recompute=lambda val, kv: ({"status": f"Routed:{val['action']}"}, "cas://tensors/t2_new", "cas://kv/k2_new"),
        event_bus=bus,
    )
    assert ok_handoff.status == "ACCEPTED"
    assert ok_handoff.provenance is not None
    assert ok_handoff.provenance.parents == ("tr_prod_99",)
    assert forked is not None
    assert forked.trace.parent_branch == "tr_prod_99"
    assert forked.invalidated_kv_refs == ("cas://kv/k2",)
    assert forked.trace.events[-1].payload_snapshot == {"status": "Routed:FastManualReview"}

    # Path B: Permanent Spec/Code evolution passes Handoff Gate AND compiles to native binary via Layer 2 rustc!
    pricing_v1 = (EXAMPLES / "scenario1_pricing.yaanl").read_text(encoding="utf-8")
    pricing_v2 = (
        pricing_v1.replace("pricing.calc_discount@1.0.0", "pricing.calc_discount@1.1.0")
        .replace("amount * 0.9", "amount * 0.85")
        .replace("mul(amount, 0.9)", "mul(amount, 0.85)")
    )
    evo_handoff = wf.run_path_b_spec_evolution(
        feedback,
        align_to_updated_unit=lambda fb: pricing_v2,
    )
    assert evo_handoff.status == "ACCEPTED"
    assert evo_handoff.provenance is not None
    assert evo_handoff.provenance.anchor["origin_trace_ref"] == "tr_prod_99"

    # Recompile evolved unit to real standalone native binary and execute!
    built = build_tier_a_bundle(pricing_v2, tmp_path / "evolved_bin", build_mode="release")
    run_res = subprocess.run([str(built.binary_path), "100.0", "true"], check=True, capture_output=True, text=True)
    assert float(run_res.stdout.strip()) == pytest.approx(85.0)


def test_self_driving_controller_convergence_unsat_and_oscillation() -> None:
    ctrl = SelfDrivingController(max_rounds=4)
    good_src = (EXAMPLES / "scenario1_pricing.yaanl").read_text(encoding="utf-8")

    # 1. Autonomous convergence: broken 0.95 -> verifier emits E_POSTCONDITION_UNPROVEN -> AI patches to 0.9
    broken_src = good_src.replace("mul(amount, 0.9)", "mul(amount, 0.95)")
    outcome_ok = ctrl.run_until_converged(
        broken_src,
        ai_patcher=lambda src, diags, step: (
            src.replace("mul(amount, 0.95)", "mul(amount, 0.9)")
            if diags[0]["error_code"] == "E_POSTCONDITION_UNPROVEN"
            else src
        ),
    )
    assert outcome_ok.status == "CONVERGED"
    assert outcome_ok.iterations == 2

    # 2. Immediate ESCALATE_TO_ALIGNMENT on unsatisfiable Spec (E_SPEC_UNSAT)
    unsat_src = """
    unit "ctrl.unsat@1.0.0"
    domain pure tier A
    spec {
      in  x : Int64 where (x > 10);
      out y : Int64;
      pre c_pre_bad : (x < 5);
    }
    impl {
      n1: Int64 = add(x, 1);
      return n1;
    }
    """
    outcome_unsat = ctrl.run_until_converged(unsat_src, ai_patcher=lambda s, d, k: s)
    assert outcome_unsat.status == "ESCALATE_TO_ALIGNMENT"
    assert outcome_unsat.iterations == 1
    assert "E_SPEC_UNSAT" in outcome_unsat.reason

    # 3. Oscillation circuit breaker: AI toggles between 0.95 and 0.96 -> escalates on step 3
    outcome_osc = ctrl.run_until_converged(
        broken_src,
        ai_patcher=lambda s, d, step: (
            s.replace("0.95", "0.96") if "0.95" in s else s.replace("0.96", "0.95")
        ),
    )
    assert outcome_osc.status == "ESCALATE_TO_ALIGNMENT"
    assert outcome_osc.iterations == 3
    assert "Oscillation detected" in outcome_osc.reason
