"""
Native Execution Path Recording (yaanl.trace/v1), D0 Exact Replay, Immutable Fork-on-Intervention,
Optional Pluggable Semantic Projection, and Four-Way Provenance (yaanl.prov/v1)
(RFC-0001 A9, RFC-0004 Sections 4-5).
Status: PROTOTYPE (subject to rewrite).
"""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Callable, Generic, Literal, TypeVar

from .event_bus import LogicalClock, RuntimeEventBus

T = TypeVar("T")
OutP = TypeVar("OutP")

TRACE_VERSION = "yaanl.trace/v1"
PROV_VERSION = "yaanl.prov/v1"

AttributionDomain = Literal[
    "INTERFACE_ALIGNMENT",
    "DETERMINISTIC_LOGIC",
    "CARRIER_FIDELITY",
    "STOCHASTIC_RUNTIME",
]


def _hash_obj(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str, ensure_ascii=False)
    return "sha256:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class ProvenanceRecord:
    """yaanl.prov/v1 — Four-way root-cause attribution node."""

    domain: AttributionDomain
    anchor: dict[str, Any]
    parents: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "prov_version": PROV_VERSION,
            "domain": self.domain,
            "anchor": dict(self.anchor),
            "parents": list(self.parents),
        }


@dataclass(frozen=True)
class StateFrame(Generic[T]):
    """
    First-class runtime state frame (RFC-0001 A9).
    Records exact tensor/KV-Cache path handles natively without forcing human-readable projection.
    """

    value: T
    tensor_path_ref: str
    kv_cache_ref: str
    target_fingerprint: str
    provenance: ProvenanceRecord


def project_frame(frame: StateFrame[T], projector: Callable[[StateFrame[T]], OutP]) -> OutP:
    """Optional pluggable white-box semantic projection invoked explicitly by AI programmer."""
    return projector(frame)


@dataclass(frozen=True)
class TraceEventRecord:
    logical_seq: int
    unit_id: str
    node_id: str
    kind: str  # "INFER" | "SEAM" | "MEM_OP" | "ATOMIC_COMMIT" | "ATOMIC_ABORT" | "EXCEPTION" | "INTERVENTION"
    input_hash: str
    output_hash: str
    seam_id: str | None = None
    tensor_path_ref: str | None = None
    kv_cache_ref: str | None = None
    carrier_prov: dict[str, Any] | None = None
    payload_snapshot: Any = None

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "logical_seq": self.logical_seq,
            "unit_id": self.unit_id,
            "node_id": self.node_id,
            "kind": self.kind,
            "input_hash": self.input_hash,
            "output_hash": self.output_hash,
        }
        if self.seam_id is not None:
            d["seam_id"] = self.seam_id
        if self.tensor_path_ref is not None:
            d["tensor_path_ref"] = self.tensor_path_ref
        if self.kv_cache_ref is not None:
            d["kv_cache_ref"] = self.kv_cache_ref
        if self.carrier_prov is not None:
            d["carrier_prov"] = dict(self.carrier_prov)
        return d


@dataclass(frozen=True)
class ExecutionTrace:
    """Immutable yaanl.trace/v1 execution trace supporting D0 replay and immutable branching."""

    trace_id: str
    bundle_fingerprint: str
    determinism_grade: Literal["D0", "D1", "D2"]
    events: tuple[TraceEventRecord, ...]
    parent_branch: str | None = None
    branch_point_seq: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "trace_version": TRACE_VERSION,
            "trace_id": self.trace_id,
            "parent_branch": self.parent_branch,
            "branch_point_seq": self.branch_point_seq,
            "bundle_fingerprint": self.bundle_fingerprint,
            "determinism_grade": self.determinism_grade,
            "events": [e.to_dict() for e in self.events],
        }


class TraceRecorder:
    """Records immutable yaanl.trace/v1 traces along a monotonic logical clock."""

    def __init__(
        self,
        trace_id: str,
        bundle_fingerprint: str,
        *,
        determinism_grade: Literal["D0", "D1", "D2"] = "D0",
        clock: LogicalClock | None = None,
        event_bus: RuntimeEventBus | None = None,
    ) -> None:
        self.trace_id = trace_id
        self.bundle_fingerprint = bundle_fingerprint
        self.determinism_grade = determinism_grade
        self.event_bus = event_bus
        self.clock = event_bus.clock if event_bus is not None else (clock or LogicalClock())
        self._events: list[TraceEventRecord] = []

    def record_infer(
        self,
        unit_id: str,
        node_id: str,
        inp: Any,
        frame: StateFrame[Any],
        carrier_prov: dict[str, Any] | None = None,
    ) -> TraceEventRecord:
        seq = (
            self.event_bus.emit("infer_done", unit_id, node_id, {"kv_cache_ref": frame.kv_cache_ref}).logical_seq
            if self.event_bus
            else self.clock.next_seq()
        )
        rec = TraceEventRecord(
            logical_seq=seq,
            unit_id=unit_id,
            node_id=node_id,
            kind="INFER",
            input_hash=_hash_obj(inp),
            output_hash=_hash_obj(frame.value),
            tensor_path_ref=frame.tensor_path_ref,
            kv_cache_ref=frame.kv_cache_ref,
            carrier_prov=carrier_prov,
            payload_snapshot=copy.deepcopy(frame.value),
        )
        self._events.append(rec)
        return rec

    def record_seam(
        self,
        unit_id: str,
        node_id: str,
        seam_id: str,
        frame: StateFrame[Any],
        mode: str = "AuditHook",
    ) -> TraceEventRecord:
        seq = (
            self.event_bus.emit("seam_hit", unit_id, node_id, {"seam_id": seam_id, "mode": mode}).logical_seq
            if self.event_bus
            else self.clock.next_seq()
        )
        rec = TraceEventRecord(
            logical_seq=seq,
            unit_id=unit_id,
            node_id=node_id,
            kind="SEAM",
            seam_id=seam_id,
            input_hash=_hash_obj(frame.value),
            output_hash=_hash_obj(frame.value),
            tensor_path_ref=frame.tensor_path_ref,
            kv_cache_ref=frame.kv_cache_ref,
            payload_snapshot=copy.deepcopy(frame.value),
        )
        self._events.append(rec)
        return rec

    def finalize(self) -> ExecutionTrace:
        return ExecutionTrace(
            trace_id=self.trace_id,
            bundle_fingerprint=self.bundle_fingerprint,
            determinism_grade=self.determinism_grade,
            events=tuple(self._events),
        )


@dataclass(frozen=True)
class InterventionResult:
    trace: ExecutionTrace
    cache_reused: bool
    invalidated_kv_refs: tuple[str, ...]
    new_kv_cache_ref: str


def replay_to_seam(trace: ExecutionTrace, seam_id: str) -> list[TraceEventRecord]:
    """
    D0 exact path replay up to and including the target seam_id.
    Enforces D0 determinism grade for raw tensor/KV-Cache path replay (RFC-0003 Section 5.2).
    """
    if trace.determinism_grade != "D0":
        raise ValueError(f"Exact tensor-path replay requires determinism_grade='D0', got {trace.determinism_grade!r}")
    replayed: list[TraceEventRecord] = []
    for ev in trace.events:
        replayed.append(ev)
        if ev.kind == "SEAM" and ev.seam_id == seam_id:
            return replayed
    raise KeyError(f"Seam '{seam_id}' not found in trace '{trace.trace_id}'")


def intervene_at_seam(
    trace: ExecutionTrace,
    seam_id: str,
    *,
    patched_value: Any | None = None,
    new_trace_id: str | None = None,
    downstream_recompute: Callable[[Any, str], tuple[Any, str, str]] | None = None,
    event_bus: RuntimeEventBus | None = None,
) -> InterventionResult:
    """
    Audit or intervene at `seam_id`:
    - Pass-through audit (`patched_value is None`): zero recompute, reuses original kv_cache_ref.
    - State intervention (`patched_value is not None`): deterministically invalidates stale downstream
      kv_cache_ref handles, forks an immutable child ExecutionTrace preserving parent immutability,
      and recomputes downstream steps from the patched state.
    """
    prefix = replay_to_seam(trace, seam_id)
    seam_ev = prefix[-1]

    if patched_value is None:
        # Pass-through audit: zero recomputation, reuse recorded KV-Cache handle
        return InterventionResult(
            trace=trace,
            cache_reused=True,
            invalidated_kv_refs=(),
            new_kv_cache_ref=seam_ev.kv_cache_ref or "",
        )

    # Intervention with state patch -> invalidate all downstream kv_cache_ref & fork immutable branch
    seam_idx = len(prefix) - 1
    stale_downstream = trace.events[seam_idx + 1 :]
    invalidated = tuple(ev.kv_cache_ref for ev in stale_downstream if ev.kv_cache_ref)

    patched_hash = _hash_obj(patched_value)
    new_kv_ref = f"cas://kv/rebuilt_{patched_hash.split(':')[1][:16]}"
    new_tensor_ref = f"cas://tensors/rebuilt_{patched_hash.split(':')[1][:16]}"

    branch_id = new_trace_id or f"{trace.trace_id}_branch_{seam_ev.logical_seq}"
    if event_bus is not None:
        int_seq = event_bus.emit(
            "intervention",
            seam_ev.unit_id,
            seam_ev.node_id,
            {"seam_id": seam_id, "parent_trace": trace.trace_id, "branch_trace": branch_id},
        ).logical_seq
    else:
        int_seq = seam_ev.logical_seq + 1

    intervention_ev = TraceEventRecord(
        logical_seq=int_seq,
        unit_id=seam_ev.unit_id,
        node_id=seam_ev.node_id,
        kind="INTERVENTION",
        seam_id=seam_id,
        input_hash=seam_ev.output_hash,
        output_hash=patched_hash,
        tensor_path_ref=new_tensor_ref,
        kv_cache_ref=new_kv_ref,
        payload_snapshot=copy.deepcopy(patched_value),
    )

    new_events: list[TraceEventRecord] = list(prefix) + [intervention_ev]

    if downstream_recompute is not None:
        cur_val = patched_value
        cur_kv = new_kv_ref
        next_seq = int_seq
        for old_ev in stale_downstream:
            next_seq += 1
            out_val, out_tensor, out_kv = downstream_recompute(cur_val, cur_kv)
            new_events.append(
                TraceEventRecord(
                    logical_seq=next_seq,
                    unit_id=old_ev.unit_id,
                    node_id=old_ev.node_id,
                    kind=old_ev.kind,
                    seam_id=old_ev.seam_id,
                    input_hash=_hash_obj(cur_val),
                    output_hash=_hash_obj(out_val),
                    tensor_path_ref=out_tensor,
                    kv_cache_ref=out_kv,
                    carrier_prov=old_ev.carrier_prov,
                    payload_snapshot=copy.deepcopy(out_val),
                )
            )
            cur_val, cur_kv = out_val, out_kv

    forked = ExecutionTrace(
        trace_id=branch_id,
        bundle_fingerprint=trace.bundle_fingerprint,
        determinism_grade=trace.determinism_grade,
        events=tuple(new_events),
        parent_branch=trace.trace_id,
        branch_point_seq=seam_ev.logical_seq,
    )
    return InterventionResult(
        trace=forked,
        cache_reused=False,
        invalidated_kv_refs=invalidated,
        new_kv_cache_ref=new_kv_ref,
    )
