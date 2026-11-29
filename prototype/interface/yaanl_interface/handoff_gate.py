"""
Engineering Handoff Gate (yaanl.handoff/v1 — RFC-0005 Section 2).
Enforces 100% syntactic & static validity + zero unresolved Typed Holes + alignment_provenance
on all artifacts crossing from Layer 4 into Layers 1/2.
Status: PROTOTYPE (subject to rewrite).
"""

from __future__ import annotations

import hashlib
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Literal

_PROTOTYPE_ROOT = Path(__file__).resolve().parents[2]
for _sub in ("core", "stdlib"):
    _p = str(_PROTOTYPE_ROOT / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from yaanl_core import YAANLParseError, compute_logical_hash, compute_spec_hash, parse_unit, verify_unit  # noqa: E402
from yaanl_stdlib import ProvenanceRecord  # noqa: E402

HANDOFF_VERSION = "yaanl.handoff/v1"

HandoffKind = Literal["SPEC_UPDATE", "FULL_UNIT", "RUNTIME_STATE_PATCH"]
SourceModality = Literal["natural_language", "multimodal_doc", "legacy_source", "human_debug_feedback"]


def _sha256_text(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class HandoffEnvelope:
    """yaanl.handoff/v1 crossing envelope."""

    handoff_kind: HandoffKind
    source_modality: SourceModality
    alignment_model: str
    raw_source_snapshot: str
    payload: Any  # .yaanl text for SPEC_UPDATE/FULL_UNIT, or dict for RUNTIME_STATE_PATCH
    unresolved_holes: tuple[str, ...] = ()
    origin_trace_ref: str | None = None

    @property
    def source_snapshot_hash(self) -> str:
        return _sha256_text(self.raw_source_snapshot)

    def to_metadata_dict(self) -> dict[str, Any]:
        return {
            "handoff_version": HANDOFF_VERSION,
            "handoff_kind": self.handoff_kind,
            "source_modality": self.source_modality,
            "alignment_model": self.alignment_model,
            "source_snapshot_hash": self.source_snapshot_hash,
            "origin_trace_ref": self.origin_trace_ref,
        }


@dataclass(frozen=True)
class HandoffResult:
    status: Literal["ACCEPTED", "NEEDS_ALIGNMENT", "REJECTED"]
    provenance: ProvenanceRecord | None = None
    ir_unit: dict[str, Any] | None = None
    validated_payload: Any = None
    unresolved_holes: tuple[str, ...] = ()
    diagnostics: list[dict[str, Any]] = field(default_factory=list)


class EngineeringHandoffGate:
    """Hard validation wall separating Layer 4 (Interface Toolchain) from Layers 1/2."""

    def validate_code_handoff(self, envelope: HandoffEnvelope) -> HandoffResult:
        if envelope.unresolved_holes:
            return HandoffResult(
                status="NEEDS_ALIGNMENT",
                unresolved_holes=envelope.unresolved_holes,
            )

        if not isinstance(envelope.payload, str):
            return HandoffResult(
                status="REJECTED",
                diagnostics=[
                    {
                        "schema": "yaanl.diag/v1",
                        "status": "FAILED",
                        "phase": "handoff_gate",
                        "error_code": "E_HANDOFF_INVALID_PAYLOAD",
                        "message": "Code/Spec handoff payload must be a .yaanl source string",
                    }
                ],
            )

        try:
            ir_unit = parse_unit(envelope.payload)
        except YAANLParseError as exc:
            return HandoffResult(status="REJECTED", diagnostics=[exc.diagnostic.to_dict()])

        report = verify_unit(ir_unit)
        if not report.passed:
            return HandoffResult(
                status="REJECTED",
                ir_unit=ir_unit,
                diagnostics=[d.to_dict() for d in report.diagnostics],
            )

        prov = ProvenanceRecord(
            domain="INTERFACE_ALIGNMENT",
            anchor={
                **envelope.to_metadata_dict(),
                "unit_id": ir_unit["unit_id"],
                "spec_hash": compute_spec_hash(ir_unit),
                "logical_hash": compute_logical_hash(ir_unit),
            },
            parents=(envelope.origin_trace_ref,) if envelope.origin_trace_ref else (),
        )
        return HandoffResult(status="ACCEPTED", provenance=prov, ir_unit=ir_unit)

    def validate_runtime_patch(
        self,
        envelope: HandoffEnvelope,
        schema_validator: Callable[[Any], tuple[bool, str | None]],
    ) -> HandoffResult:
        if envelope.unresolved_holes:
            return HandoffResult(status="NEEDS_ALIGNMENT", unresolved_holes=envelope.unresolved_holes)

        ok, err = schema_validator(envelope.payload)
        if not ok:
            return HandoffResult(
                status="REJECTED",
                diagnostics=[
                    {
                        "schema": "yaanl.diag/v1",
                        "status": "FAILED",
                        "phase": "handoff_gate",
                        "error_code": "E_RUNTIME_SCHEMA_VIOLATION",
                        "message": err or "Runtime payload failed strict Spec input schema validation",
                    }
                ],
            )

        patch_hash = "sha256:" + hashlib.sha256(
            json.dumps(envelope.payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
        ).hexdigest()
        prov = ProvenanceRecord(
            domain="INTERFACE_ALIGNMENT",
            anchor={
                **envelope.to_metadata_dict(),
                "patch_hash": patch_hash,
            },
            parents=(envelope.origin_trace_ref,) if envelope.origin_trace_ref else (),
        )
        return HandoffResult(status="ACCEPTED", provenance=prov, validated_payload=envelope.payload)
