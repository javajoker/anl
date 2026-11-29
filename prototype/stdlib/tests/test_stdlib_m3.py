"""
M3 Acceptance Test Suite for prototype/stdlib (RFC-0004, RFC-0006).
Validates Scenario 4 (Mixed-Container Atomic Rollback + L_eff), Scenario 5 (D0 Replay +
Fork-on-Intervention + Optional Projection), Open 4-Axis Registry, and jlog-yaanl Event Bus.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

PROTOTYPE_DIR = Path(__file__).resolve().parents[2]
STDLIB_DIR = str(PROTOTYPE_DIR / "stdlib")
if STDLIB_DIR not in sys.path:
    sys.path.insert(0, STDLIB_DIR)

from yaanl_stdlib import (  # noqa: E402
    BoundExceededError,
    ExactStore,
    JLogYaanl,
    MemoryTraitProfile,
    MemoryTraitRegistry,
    MissingCompensationError,
    ProvenanceRecord,
    RuntimeEventBus,
    SemanticMemory,
    StateFrame,
    TraceLog,
    TraceRecorder,
    WorkingBuffer,
    intervene_at_seam,
    project_frame,
    replay_to_seam,
    run_atomic,
)


def test_open_4axis_memory_trait_registry() -> None:
    reg = MemoryTraitRegistry()
    assert reg.get("ExactStore").fidelity == "Lossless"
    assert reg.get("ExactStore").atomicity == "AtomicRollback"
    assert reg.get("SemanticMemory").fidelity == "BoundedLossy"
    assert reg.get("SemanticMemory").atomicity == "Compensable"
    assert reg.get("LatentMemory").representation == "TensorParametric"

    # Register a future AI memory architecture without modifying core grammar
    reg.register(
        MemoryTraitProfile(
            "TitansFastWeights", "LatentOpaque", "TensorParametric", "TemporalDecaying", "AtomicRollback"
        )
    )
    assert reg.get("TitansFastWeights").mutability == "TemporalDecaying"


def test_scenario4_mixed_container_atomic_rollback_and_compensation() -> None:
    bus = RuntimeEventBus()
    acct: ExactStore[str, int] = ExactStore("acct_store")
    audit: TraceLog[str] = TraceLog("audit_log")
    wbuf: WorkingBuffer[str] = WorkingBuffer("work_buf", l_eff_capacity=2, overflow_policy="RaiseBoundExceeded")
    vec: SemanticMemory[str] = SemanticMemory("vec_mem", recall_at_k_bound=0.95)

    # Seed initial state
    acct.write("u1", 1000)
    wbuf.push("ctx_0")
    wbuf.push("ctx_1")  # Now full at L_eff = 2!

    # 1. Attempting atomic(...) with Compensable SemanticMemory WITHOUT on_abort MUST fail
    with pytest.raises(MissingCompensationError):
        run_atomic([acct, vec], lambda: None)

    # 2. Mid-transaction BoundExceededError rolls back ALL AtomicRollback containers 100%
    #    AND triggers explicit on_abort compensation on external SemanticMemory
    compensated_keys: list[str] = []

    def body_that_overflows() -> str:
        acct.write("u1", 500)
        audit.append("debited_500", logical_seq=bus.clock.current, unit_id="pay@1.0.0", node_id="n1")
        vec.upsert("doc_tx1", "order debit 500", "tx1_summary")
        # Overflow L_eff=2 -> raises BoundExceededError (no silent summarization!)
        wbuf.push("ctx_2_overflow")
        return "OK"

    def compensate_vec(exc: Exception) -> str:
        assert isinstance(exc, BoundExceededError)
        vec.remove("doc_tx1")
        compensated_keys.append("doc_tx1")
        return "ABORTED_CLEANLY"

    outcome = run_atomic(
        [acct, audit, wbuf, vec],
        body_that_overflows,
        on_abort=compensate_vec,
        unit_id="pay@1.0.0",
        node_id="n_tx",
        event_bus=bus,
    )

    assert outcome.committed is False
    assert outcome.value == "ABORTED_CLEANLY"
    assert outcome.compensated is True
    assert set(outcome.rolled_back_containers) == {"acct_store", "audit_log", "work_buf"}

    # Verify 100% rollback (zero torn state!)
    assert acct.read("u1") == 1000
    assert len(audit) == 0
    assert wbuf.items() == ("ctx_0", "ctx_1")
    # Verify external SemanticMemory was compensated
    assert len(vec) == 0
    assert compensated_keys == ["doc_tx1"]

    # 3. Successful atomic transaction commits cleanly under monotonic logical_seq
    wbuf_evict: WorkingBuffer[str] = WorkingBuffer("work_buf_evict", l_eff_capacity=2, overflow_policy="EvictOldest")
    wbuf_evict.push("a")
    wbuf_evict.push("b")
    ok_outcome = run_atomic(
        [acct, audit, wbuf_evict, vec],
        lambda: (
            acct.write("u1", 800),
            audit.append("debited_200", logical_seq=bus.clock.current, unit_id="pay@1.0.0", node_id="n2"),
            wbuf_evict.push("c"),
            vec.upsert("doc_tx2", "order debit 200 vip", "tx2_summary"),
            "COMMITTED",
        )[-1],
        on_abort=lambda e: "FAIL",
        event_bus=bus,
    )
    assert ok_outcome.committed is True
    assert ok_outcome.logical_seq > outcome.logical_seq
    assert acct.read("u1") == 800
    assert len(audit) == 1
    assert wbuf_evict.items() == ("b", "c")
    hits = vec.query("debit vip")
    assert len(hits) == 1 and hits[0].value == "tx2_summary"


def test_scenario5_d0_replay_fork_on_intervention_and_optional_projection() -> None:
    bus = RuntimeEventBus()
    rec = TraceRecorder("tr_orig", "sha256:bundle_fp_1", determinism_grade="D0", event_bus=bus)

    prov1 = ProvenanceRecord(
        domain="STOCHASTIC_RUNTIME",
        anchor={"target_fingerprint": "sha256:fp_d0", "seed": 42, "tensor_path_ref": "cas://tensors/step1"},
    )
    frame1 = StateFrame(
        value={"score": 0.82, "action": "Hold"},
        tensor_path_ref="cas://tensors/step1",
        kv_cache_ref="cas://kv/step1_orig",
        target_fingerprint="sha256:fp_d0",
        provenance=prov1,
    )
    frame2 = StateFrame(
        value={"final_route": "ManualQueue"},
        tensor_path_ref="cas://tensors/step2",
        kv_cache_ref="cas://kv/step2_orig",
        target_fingerprint="sha256:fp_d0",
        provenance=ProvenanceRecord(domain="CARRIER_FIDELITY", anchor={"layer": "L3_SUBMATRIX", "hash": "sha256:l3"}),
    )

    rec.record_infer("risk@1.0.0", "n4", {"amount": 6000.0}, frame1, {"layer": "L3_SUBMATRIX", "hash": "sha256:l3"})
    rec.record_seam("risk@1.0.0", "n5", "s_review_1", frame1, mode="InterventionGate")
    rec.record_infer("risk@1.0.0", "n8", frame1.value, frame2, {"layer": "L3_SUBMATRIX", "hash": "sha256:l3"})
    orig_trace = rec.finalize()

    # 1. Exact D0 replay to seam
    replayed = replay_to_seam(orig_trace, "s_review_1")
    assert len(replayed) == 2
    assert replayed[-1].seam_id == "s_review_1"
    assert replayed[-1].kv_cache_ref == "cas://kv/step1_orig"

    # 2. Optional pluggable human projection (zero overhead on hot path)
    md = project_frame(frame1, lambda f: f"Decision={f.value['action']} (score={f.value['score']})")
    assert md == "Decision=Hold (score=0.82)"

    # 3. Pass-through audit (no modification) reuses KV-Cache with zero invalidation
    pass_res = intervene_at_seam(orig_trace, "s_review_1", patched_value=None)
    assert pass_res.cache_reused is True
    assert pass_res.invalidated_kv_refs == ()
    assert pass_res.new_kv_cache_ref == "cas://kv/step1_orig"
    assert pass_res.trace.trace_id == "tr_orig"

    # 4. State intervention forks an immutable child trace & invalidates stale downstream KV-Cache
    patched = {"score": 0.40, "action": "FastManualReview"}
    fork_res = intervene_at_seam(
        orig_trace,
        "s_review_1",
        patched_value=patched,
        downstream_recompute=lambda val, kv: (
            {"final_route": f"Recomputed_{val['action']}"},
            "cas://tensors/step2_rebuilt",
            "cas://kv/step2_rebuilt",
        ),
        event_bus=bus,
    )
    assert fork_res.cache_reused is False
    assert fork_res.invalidated_kv_refs == ("cas://kv/step2_orig",)
    assert fork_res.trace.parent_branch == "tr_orig"
    assert fork_res.trace.branch_point_seq == replayed[-1].logical_seq
    # Parent trace remains 100% immutable
    assert len(orig_trace.events) == 3
    assert orig_trace.events[-1].kv_cache_ref == "cas://kv/step2_orig"
    # Forked trace contains INTERVENTION + recomputed downstream event with new KV-Cache ref
    assert fork_res.trace.events[2].kind == "INTERVENTION"
    assert fork_res.trace.events[3].kv_cache_ref == "cas://kv/step2_rebuilt"
    assert fork_res.trace.events[3].payload_snapshot == {"final_route": "Recomputed_FastManualReview"}

    # 5. Non-D0 trace rejected from exact tensor-path replay
    d1_trace = TraceRecorder("tr_d1", "sha256:fp", determinism_grade="D1").finalize()
    with pytest.raises(ValueError, match="requires determinism_grade='D0'"):
        replay_to_seam(d1_trace, "s_review_1")


def test_primitive_event_bus_and_jlog_dynamic_level_switching() -> None:
    bus = RuntimeEventBus()
    jlog = JLogYaanl(level="WARN")
    jlog.attach(bus)

    bus.emit("unit_enter", "risk@1.0.0", "n0")  # DEBUG -> filtered out
    bus.emit("infer_done", "risk@1.0.0", "n4")  # INFO -> filtered out
    bus.emit("atomic_abort", "risk@1.0.0", "n_tx")  # WARN -> captured
    bus.emit("exception_raised", "risk@1.0.0", "n6")  # ERROR -> captured

    assert [r["kind"] for r in jlog.records] == ["atomic_abort", "exception_raised"]

    # Dynamically switch business log level at runtime with ZERO core code changes
    jlog.set_level("DEBUG")
    bus.emit("unit_enter", "risk@1.0.0", "n0")
    bus.emit("seam_hit", "risk@1.0.0", "n5")

    assert [r["kind"] for r in jlog.records] == [
        "atomic_abort",
        "exception_raised",
        "unit_enter",
        "seam_hit",
    ]
    # Verify strictly monotonic logical_seq across all events
    seqs = [e.logical_seq for e in bus.history]
    assert seqs == sorted(seqs) and len(set(seqs)) == len(seqs)
