"""
yaanl.diag/v1 — Machine-Consumable Structured Verification Diagnostics (RFC-0001 A8, RFC-0002 Section 5.2).
Status: PROTOTYPE (subject to rewrite).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class DiagnosticPacket:
    """Structured diagnostic packet conforming to yaanl.diag/v1."""

    phase: str  # "parse" | "type_check" | "domain_check" | "memory_check" | "smt_verify"
    unit_id: str
    error_code: str
    message: str
    contract_id: str | None = None
    culprit_nodes: list[str] = field(default_factory=list)
    counterexample: dict[str, Any] | None = None
    minimal_dep_slice: list[str] = field(default_factory=list)
    location: dict[str, int] | None = None

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "schema": "yaanl.diag/v1",
            "status": "FAILED",
            "phase": self.phase,
            "unit_id": self.unit_id,
            "error_code": self.error_code,
            "message": self.message,
            "contract_id": self.contract_id,
            "culprit_nodes": list(self.culprit_nodes),
            "counterexample": self.counterexample,
            "minimal_dep_slice": list(self.minimal_dep_slice),
        }
        if self.location is not None:
            payload["location"] = dict(self.location)
        return payload


class YAANLParseError(Exception):
    """Structured parse error carrying a yaanl.diag/v1 packet."""

    def __init__(self, message: str, line: int, col: int, unit_id: str = "<unknown>") -> None:
        super().__init__(f"{message} (line {line}, col {col})")
        self.diagnostic = DiagnosticPacket(
            phase="parse",
            unit_id=unit_id,
            error_code="E_PARSE_SYNTAX",
            message=message,
            location={"line": line, "col": col},
        )
