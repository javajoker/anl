"""
YAANL Core Prototype (Layer 1: RFC-0001, RFC-0002 v1.2, RFC-0004, RFC-0006).
Status: PROTOTYPE (explicitly experimental; subject to rewrite).
"""

from .checker import DEFAULT_MEMORY_TRAITS, MemoryTraitProfile, VerificationReport, verify_unit
from .diagnostics import DiagnosticPacket, YAANLParseError
from .ir import IR_VERSION, canonical_json, compute_logical_hash, compute_spec_hash
from .parser import parse_source, parse_unit
from .printer import print_unit

__all__ = [
    "DEFAULT_MEMORY_TRAITS",
    "DiagnosticPacket",
    "IR_VERSION",
    "MemoryTraitProfile",
    "VerificationReport",
    "YAANLParseError",
    "canonical_json",
    "compute_logical_hash",
    "compute_spec_hash",
    "parse_source",
    "parse_unit",
    "print_unit",
    "verify_unit",
]
