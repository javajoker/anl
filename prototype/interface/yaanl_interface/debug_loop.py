"""
Human-in-the-Loop Multi-Modal Debug Workflow (yaanl.debug_feedback/v1 — RFC-0005 Section 5)
& AI Toolchain Self-Driving Controller with ESCALATE_TO_ALIGNMENT Guardrail (RFC-0005 Section 4).
Status: PROTOTYPE (subject to rewrite).
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Literal

_PROTOTYPE_ROOT = Path(__file__).resolve().parents[2]
for _sub in ("core", "stdlib"):
    _p = str(_PROTOTYPE_ROOT / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from yaanl_core import YAANLParseError, compute_logical_hash, parse_unit, verify_unit  # noqa: E402
from yaanl_stdlib import (  # noqa: E402
    ExecutionTrace,
    InterventionResult,
    ProvenanceRecord,
    RuntimeEventBus,
    intervene_at_seam,
)

from .handoff_gate import EngineeringHandoffGate, HandoffEnvelope, HandoffResult

DEBUG_FEEDBACK_VERSION = "yaanl.debug_feedback/v1"


@dataclass(frozen=True)
class DebugFeedbackEnvelope:
    """yaanl.debug_feedback/v1 capturing human multi-modal intervention context."""

    trace_id: str
    seam_id: str
    logical_seq: int
    bundle_fingerprint: str
    provenance: ProvenanceRecord
    human_modality: Literal["natural_language", "multimodal_doc"]
    human_instruction: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": DEBUG_FEEDBACK_VERSION,
            "trace_id": self.trace_id,
            "seam_id": self.seam_id,
            "logical_seq": self.logical_seq,
            "bundle_fingerprint": self.bundle_fingerprint,
            "provenance": self.provenance.to_dict(),
            "human_modality": self.human_modality,
            "human_instruction": self.human_instruction,
        }


class HumanDebugWorkflow:
    """
    Orchestrates the two standardized human-in-the-loop debug paths (RFC-0005 Section 5.2):
    - Path A: Ephemeral Runtime State Override (patches THIS run only, forks immutable trace branch).
    - Path B: Permanent Requirement Approximation & Code Evolution (refines Spec/Impl across Handoff Gate).
    """

    def __init__(self, gate: EngineeringHandoffGate | None = None) -> None:
        self.gate = gate or EngineeringHandoffGate()

    def run_path_a_ephemeral_override(
        self,
        trace: ExecutionTrace,
        feedback: DebugFeedbackEnvelope,
        *,
        align_to_patch: Callable[[DebugFeedbackEnvelope], Any],
        schema_validator: Callable[[Any], tuple[bool, str | None]],
        downstream_recompute: Callable[[Any, str], tuple[Any, str, str]] | None = None,
        alignment_model: str = "frontier-aligner-v1",
        event_bus: RuntimeEventBus | None = None,
    ) -> tuple[HandoffResult, InterventionResult | None]:
        candidate_patch = align_to_patch(feedback)
        env = HandoffEnvelope(
            handoff_kind="RUNTIME_STATE_PATCH",
            source_modality="human_debug_feedback",
            alignment_model=alignment_model,
            raw_source_snapshot=feedback.human_instruction,
            payload=candidate_patch,
            origin_trace_ref=feedback.trace_id,
        )
        handoff = self.gate.validate_runtime_patch(env, schema_validator)
        if handoff.status != "ACCEPTED":
            return handoff, None

        intervened = intervene_at_seam(
            trace,
            feedback.seam_id,
            patched_value=handoff.validated_payload,
            downstream_recompute=downstream_recompute,
            event_bus=event_bus,
        )
        return handoff, intervened

    def run_path_b_spec_evolution(
        self,
        feedback: DebugFeedbackEnvelope,
        *,
        align_to_updated_unit: Callable[[DebugFeedbackEnvelope], str],
        alignment_model: str = "frontier-aligner-v1",
    ) -> HandoffResult:
        updated_source = align_to_updated_unit(feedback)
        env = HandoffEnvelope(
            handoff_kind="FULL_UNIT",
            source_modality="human_debug_feedback",
            alignment_model=alignment_model,
            raw_source_snapshot=feedback.human_instruction,
            payload=updated_source,
            origin_trace_ref=feedback.trace_id,
        )
        return self.gate.validate_code_handoff(env)


@dataclass(frozen=True)
class SelfDrivingOutcome:
    status: Literal["CONVERGED", "ESCALATE_TO_ALIGNMENT"]
    iterations: int
    reason: str
    final_source: str
    final_ir: dict[str, Any] | None = None
    last_diagnostics: list[dict[str, Any]] = field(default_factory=list)


class SelfDrivingController:
    """
    AI Toolchain Self-Driving Control Loop with Unsatisfiability & Oscillation Circuit Breaker
    (RFC-0005 Section 4).
    """

    def __init__(self, *, max_rounds: int = 4) -> None:
        self.max_rounds = max_rounds

    def run_until_converged(
        self,
        initial_source: str,
        ai_patcher: Callable[[str, list[dict[str, Any]], int], str],
    ) -> SelfDrivingOutcome:
        current_source = initial_source
        seen_hashes: set[str] = set()
        last_diags: list[dict[str, Any]] = []

        for step in range(1, self.max_rounds + 1):
            try:
                ir_unit = parse_unit(current_source)
            except YAANLParseError as exc:
                last_diags = [exc.diagnostic.to_dict()]
                current_source = ai_patcher(current_source, last_diags, step)
                continue

            lhash = compute_logical_hash(ir_unit)
            report = verify_unit(ir_unit)
            if report.passed:
                return SelfDrivingOutcome(
                    status="CONVERGED",
                    iterations=step,
                    reason="Static and formal contract verification passed",
                    final_source=current_source,
                    final_ir=ir_unit,
                    last_diagnostics=[],
                )

            last_diags = [d.to_dict() for d in report.diagnostics]

            # Guardrail 1: Immediate escalation on unsatisfiable Spec (E_SPEC_UNSAT)
            if any(d["error_code"] == "E_SPEC_UNSAT" for d in last_diags):
                return SelfDrivingOutcome(
                    status="ESCALATE_TO_ALIGNMENT",
                    iterations=step,
                    reason="E_SPEC_UNSAT: Specification is contradictory and cannot be satisfied by patching Impl",
                    final_source=current_source,
                    final_ir=ir_unit,
                    last_diagnostics=last_diags,
                )

            # Guardrail 2: Oscillation detection (revisited failing logical_hash)
            if lhash in seen_hashes:
                return SelfDrivingOutcome(
                    status="ESCALATE_TO_ALIGNMENT",
                    iterations=step,
                    reason=f"Oscillation detected: logical_hash {lhash} repeated without convergence",
                    final_source=current_source,
                    final_ir=ir_unit,
                    last_diagnostics=last_diags,
                )
            seen_hashes.add(lhash)

            if step < self.max_rounds:
                current_source = ai_patcher(current_source, last_diags, step)

        # Guardrail 3: Max rounds exhausted without convergence
        return SelfDrivingOutcome(
            status="ESCALATE_TO_ALIGNMENT",
            iterations=self.max_rounds,
            reason=f"Failed to converge within max_rounds={self.max_rounds}",
            final_source=current_source,
            final_ir=None,
            last_diagnostics=last_diags,
        )
