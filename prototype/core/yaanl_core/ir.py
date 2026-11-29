"""
yaanl.ir/v1 — Canonical IR Utilities, Logical Content Hashing & Spec Hashing (RFC-0002 v1.2).
Status: PROTOTYPE (subject to rewrite).
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

IR_VERSION = "yaanl.ir/v1"


def canonical_json(obj: Any) -> str:
    """Deterministic canonical JSON serialization (sorted keys, compact separators, UTF-8)."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_spec_hash(ir_unit: dict[str, Any]) -> str:
    """Compute immutable SHA-256 hash of the unit's Specification + Types + ID anchor (C4)."""
    spec_payload = {
        "ir_version": ir_unit.get("ir_version", IR_VERSION),
        "unit_id": ir_unit["unit_id"],
        "types": ir_unit.get("types", []),
        "spec": ir_unit["spec"],
    }
    digest = hashlib.sha256(canonical_json(spec_payload).encode("utf-8")).hexdigest()
    return f"sha256:{digest}"


def compute_logical_hash(ir_unit: dict[str, Any]) -> str:
    """
    Compute deterministic SHA-256 logical content hash (RFC-0002 Section 1).
    Strictly EXCLUDES non-semantic metadata (@ai-hint and @doc).
    """
    logical_payload = {
        "ir_version": ir_unit.get("ir_version", IR_VERSION),
        "unit_id": ir_unit["unit_id"],
        "domain": ir_unit["domain"],
        "tier": ir_unit["tier"],
        "deps": ir_unit["deps"],
        "types": ir_unit["types"],
        "spec": ir_unit["spec"],
        "impl": ir_unit["impl"],
    }
    digest = hashlib.sha256(canonical_json(logical_payload).encode("utf-8")).hexdigest()
    return f"sha256:{digest}"


def attach_hashes(ir_unit: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of ir_unit with up-to-date logical_hash and spec_hash attached."""
    enriched = dict(ir_unit)
    enriched["ir_version"] = IR_VERSION
    enriched["spec_hash"] = compute_spec_hash(enriched)
    enriched["logical_hash"] = compute_logical_hash(enriched)
    return enriched
