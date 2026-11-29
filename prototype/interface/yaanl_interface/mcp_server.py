"""
YAANL Toolchain Control Plane — Standard MCP (Model Context Protocol) Stdio Server
(RFC-0005 Section 4). Zero external dependencies (Python 3.12 stdlib JSON-RPC 2.0 over stdio).
Allows ANY MCP-capable LLM or agent harness to parse, format, verify, handoff-gate,
compile to native Rust binaries, execute native binaries, and track self-driving convergence.
Status: PROTOTYPE (subject to rewrite).
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

_PROTOTYPE_ROOT = Path(__file__).resolve().parents[2]
for _sub in ("core", "compiler", "stdlib", "interface"):
    _p = str(_PROTOTYPE_ROOT / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from yaanl_compiler import LoweringError, build_tier_a_bundle  # noqa: E402
from yaanl_core import (  # noqa: E402
    YAANLParseError,
    compute_logical_hash,
    compute_spec_hash,
    parse_unit,
    print_unit,
    verify_unit,
)
from yaanl_interface.handoff_gate import EngineeringHandoffGate, HandoffEnvelope  # noqa: E402
from yaanl_stdlib import (  # noqa: E402
    ExecutionTrace,
    ProvenanceRecord,
    StateFrame,
    TraceEventRecord,
    intervene_at_seam,
)

MCP_PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "yaanl-toolchain-mcp", "version": "0.1.0-prototype"}

REPO_ROOT = _PROTOTYPE_ROOT.parent
EXAMPLES_DIR = _PROTOTYPE_ROOT / "core" / "examples"


TOOLS_SCHEMA: list[dict[str, Any]] = [
    {
        "name": "yaanl_parse",
        "description": "Parse a .yaanl unit into Canonical IR (yaanl.ir/v1) with spec_hash and metadata-excluding logical_hash.",
        "inputSchema": {
            "type": "object",
            "properties": {"source": {"type": "string", "description": "YAANL unit source text"}},
            "required": ["source"],
        },
    },
    {
        "name": "yaanl_format",
        "description": "Round-trip a .yaanl unit through Canonical IR back to canonical Regular Linear Surface (.yaanl).",
        "inputSchema": {
            "type": "object",
            "properties": {"source": {"type": "string"}},
            "required": ["source"],
        },
    },
    {
        "name": "yaanl_verify",
        "description": "Run RFC-0002 v1.2 static verification (SSA, strong types, domain lattice, Tier A/B/C purity, atomic MemTrait checks, bounded Spec contract prover). Returns PASSED or yaanl.diag/v1 diagnostics.",
        "inputSchema": {
            "type": "object",
            "properties": {"source": {"type": "string"}},
            "required": ["source"],
        },
    },
    {
        "name": "yaanl_handoff_validate",
        "description": "Validate a Layer 4 candidate artifact across the Engineering Handoff Gate (yaanl.handoff/v1), enforcing zero unresolved Typed Holes, static verification, and INTERFACE_ALIGNMENT provenance.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "source": {"type": "string"},
                "handoff_kind": {"type": "string", "enum": ["SPEC_UPDATE", "FULL_UNIT"]},
                "source_modality": {
                    "type": "string",
                    "enum": ["natural_language", "multimodal_doc", "legacy_source", "human_debug_feedback"],
                },
                "alignment_model": {"type": "string"},
                "raw_source_snapshot": {"type": "string"},
                "unresolved_holes": {"type": "array", "items": {"type": "string"}},
                "origin_trace_ref": {"type": ["string", "null"]},
            },
            "required": ["source", "raw_source_snapshot"],
        },
    },
    {
        "name": "yaanl_build",
        "description": "Compile a verified Tier A (domain pure) .yaanl unit via Rust/rustc into a standalone native binary + yaanl.bundle/v1 Dual-Axis Manifest.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "source": {"type": "string"},
                "out_dir": {"type": "string", "description": "Optional output directory (defaults to a temporary build dir)"},
                "build_mode": {"type": "string", "enum": ["dev", "hotfix", "release"], "default": "release"},
            },
            "required": ["source"],
        },
    },
    {
        "name": "yaanl_run_native",
        "description": "Execute a compiled YAANL Tier A standalone native binary with positional CLI arguments.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "binary_path": {"type": "string"},
                "args": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["binary_path", "args"],
        },
    },
    {
        "name": "yaanl_self_drive_step",
        "description": "Evaluate one autonomous verify-and-track step with E_SPEC_UNSAT and logical_hash oscillation detection (RFC-0005 Section 4). Returns CONVERGED, CONTINUE, or ESCALATE_TO_ALIGNMENT.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "session_id": {"type": "string"},
                "source": {"type": "string"},
                "max_rounds": {"type": "integer", "default": 4},
            },
            "required": ["session_id", "source"],
        },
    },
    {
        "name": "yaanl_intervene_trace",
        "description": "Replay a D0 yaanl.trace/v1 trace to a seam_id and perform either pass-through audit (KV-Cache reused) or Path A state intervention (forks immutable child trace and invalidates stale downstream KV-Cache).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "trace": {"type": "object"},
                "seam_id": {"type": "string"},
                "patched_value": {},
            },
            "required": ["trace", "seam_id"],
        },
    },
]

RESOURCES_LIST: list[dict[str, Any]] = [
    {
        "uri": "yaanl://docs/ebnf-cheatsheet",
        "name": "YAANL EBNF & Language Cheatsheet",
        "mimeType": "text/markdown",
        "description": "Concise RFC-0002 v1.2 grammar and AI-native authoring rules.",
    },
    {
        "uri": "yaanl://examples/scenario1",
        "name": "Golden Scenario 1: Tier A Pricing Engine (.yaanl)",
        "mimeType": "text/plain",
        "description": "Complete pure Tier A unit compilable to standalone native binary.",
    },
    {
        "uri": "yaanl://examples/scenario2",
        "name": "Golden Scenario 2: Hybrid Risk Engine (.yaanl)",
        "mimeType": "text/plain",
        "description": "Complete stochastic Tier B unit with infer.seeded, seam, assert, try/catch/finally, and jlog-yaanl.",
    },
]


class YAANLMCPServer:
    """Stateful MCP JSON-RPC 2.0 server for the YAANL Toolchain Control Plane."""

    def __init__(self) -> None:
        self._gate = EngineeringHandoffGate()
        self._sessions: dict[str, dict[str, Any]] = {}

    def handle_request(self, req: dict[str, Any]) -> dict[str, Any] | None:
        method = req.get("method")
        req_id = req.get("id")
        params = req.get("params") or {}

        # Notifications have no id and expect no response
        if req_id is None:
            return None

        try:
            if method == "initialize":
                return self._ok(
                    req_id,
                    {
                        "protocolVersion": MCP_PROTOCOL_VERSION,
                        "capabilities": {"tools": {}, "resources": {}},
                        "serverInfo": SERVER_INFO,
                    },
                )
            if method == "ping":
                return self._ok(req_id, {})
            if method == "tools/list":
                return self._ok(req_id, {"tools": TOOLS_SCHEMA})
            if method == "tools/call":
                name = params.get("name", "")
                arguments = params.get("arguments") or {}
                payload, is_err = self._call_tool(name, arguments)
                return self._ok(
                    req_id,
                    {
                        "content": [{"type": "text", "text": json.dumps(payload, indent=2, ensure_ascii=False)}],
                        "isError": is_err,
                    },
                )
            if method == "resources/list":
                return self._ok(req_id, {"resources": RESOURCES_LIST})
            if method == "resources/read":
                uri = params.get("uri", "")
                text, mime = self._read_resource(uri)
                return self._ok(req_id, {"contents": [{"uri": uri, "mimeType": mime, "text": text}]})

            return self._err(req_id, -32601, f"Method not found: {method}")
        except Exception as exc:
            return self._err(req_id, -32603, str(exc))

    def _ok(self, req_id: Any, result: dict[str, Any]) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    def _err(self, req_id: Any, code: int, message: str) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}

    def _read_resource(self, uri: str) -> tuple[str, str]:
        if uri == "yaanl://docs/ebnf-cheatsheet":
            p = REPO_ROOT / "skills" / "yaanl-engineer" / "references" / "ebnf-cheatsheet.md"
            if p.exists():
                return p.read_text(encoding="utf-8"), "text/markdown"
            return (REPO_ROOT / "docs" / "rfcs" / "RFC-0002-core-grammar-type-system-ir.md").read_text(encoding="utf-8"), "text/markdown"
        if uri == "yaanl://examples/scenario1":
            return (EXAMPLES_DIR / "scenario1_pricing.yaanl").read_text(encoding="utf-8"), "text/plain"
        if uri == "yaanl://examples/scenario2":
            return (EXAMPLES_DIR / "scenario2_risk.yaanl").read_text(encoding="utf-8"), "text/plain"
        raise ValueError(f"Unknown resource URI: {uri}")

    def _call_tool(self, name: str, args: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        if name == "yaanl_parse":
            try:
                ir = parse_unit(args["source"])
                return {"status": "OK", "ir": ir}, False
            except YAANLParseError as exc:
                return exc.diagnostic.to_dict(), True

        if name == "yaanl_format":
            try:
                ir = parse_unit(args["source"])
                formatted = print_unit(ir)
                return {
                    "status": "OK",
                    "formatted": formatted,
                    "logical_hash": compute_logical_hash(ir),
                    "spec_hash": compute_spec_hash(ir),
                }, False
            except YAANLParseError as exc:
                return exc.diagnostic.to_dict(), True

        if name == "yaanl_verify":
            try:
                ir = parse_unit(args["source"])
            except YAANLParseError as exc:
                return exc.diagnostic.to_dict(), True
            report = verify_unit(ir)
            payload = report.to_dict()
            payload["logical_hash"] = compute_logical_hash(ir)
            payload["spec_hash"] = compute_spec_hash(ir)
            return payload, not report.passed

        if name == "yaanl_handoff_validate":
            env = HandoffEnvelope(
                handoff_kind=args.get("handoff_kind", "FULL_UNIT"),
                source_modality=args.get("source_modality", "natural_language"),
                alignment_model=args.get("alignment_model", "mcp-client-llm"),
                raw_source_snapshot=args["raw_source_snapshot"],
                payload=args["source"],
                unresolved_holes=tuple(args.get("unresolved_holes") or ()),
                origin_trace_ref=args.get("origin_trace_ref"),
            )
            res = self._gate.validate_code_handoff(env)
            return {
                "status": res.status,
                "unresolved_holes": list(res.unresolved_holes),
                "provenance": res.provenance.to_dict() if res.provenance else None,
                "unit_id": res.ir_unit["unit_id"] if res.ir_unit else None,
                "logical_hash": res.ir_unit.get("logical_hash") if res.ir_unit else None,
                "diagnostics": res.diagnostics,
            }, res.status != "ACCEPTED"

        if name == "yaanl_build":
            out_dir = Path(args["out_dir"]) if args.get("out_dir") else Path(tempfile.mkdtemp(prefix="yaanl_build_"))
            mode = args.get("build_mode", "release")
            try:
                res = build_tier_a_bundle(args["source"], out_dir, build_mode=mode)
                return {
                    "status": "BUILT",
                    "rust_source_path": str(res.rust_source_path),
                    "binary_path": str(res.binary_path),
                    "manifest_path": str(res.manifest_path),
                    "manifest": res.manifest,
                }, False
            except (YAANLParseError, LoweringError) as exc:
                return {"status": "FAILED", "error": str(exc)}, True

        if name == "yaanl_run_native":
            binary = Path(args["binary_path"])
            if not binary.exists():
                return {"status": "FAILED", "error": f"Binary not found: {binary}"}, True
            proc = subprocess.run([str(binary), *[str(a) for a in args["args"]]], capture_output=True, text=True)
            return {
                "status": "OK" if proc.returncode == 0 else "NONZERO_EXIT",
                "returncode": proc.returncode,
                "stdout": proc.stdout.strip(),
                "stderr": proc.stderr.strip(),
            }, proc.returncode != 0

        if name == "yaanl_self_drive_step":
            sid = args["session_id"]
            max_rounds = int(args.get("max_rounds", 4))
            sess = self._sessions.setdefault(sid, {"step": 0, "seen_hashes": set()})
            sess["step"] += 1
            step = sess["step"]

            try:
                ir = parse_unit(args["source"])
            except YAANLParseError as exc:
                d = exc.diagnostic.to_dict()
                status = "ESCALATE_TO_ALIGNMENT" if step >= max_rounds else "CONTINUE"
                return {"status": status, "step": step, "diagnostics": [d]}, status != "CONVERGED"

            lhash = compute_logical_hash(ir)
            rep = verify_unit(ir)
            if rep.passed:
                return {
                    "status": "CONVERGED",
                    "step": step,
                    "unit_id": ir["unit_id"],
                    "logical_hash": lhash,
                    "spec_hash": compute_spec_hash(ir),
                    "diagnostics": [],
                }, False

            diags = [d.to_dict() for d in rep.diagnostics]
            if any(d["error_code"] == "E_SPEC_UNSAT" for d in diags):
                return {
                    "status": "ESCALATE_TO_ALIGNMENT",
                    "step": step,
                    "reason": "E_SPEC_UNSAT",
                    "diagnostics": diags,
                }, True
            if lhash in sess["seen_hashes"]:
                return {
                    "status": "ESCALATE_TO_ALIGNMENT",
                    "step": step,
                    "reason": f"OSCILLATION:{lhash}",
                    "diagnostics": diags,
                }, True
            sess["seen_hashes"].add(lhash)
            if step >= max_rounds:
                return {
                    "status": "ESCALATE_TO_ALIGNMENT",
                    "step": step,
                    "reason": f"MAX_ROUNDS_EXCEEDED:{max_rounds}",
                    "diagnostics": diags,
                }, True
            return {"status": "CONTINUE", "step": step, "logical_hash": lhash, "diagnostics": diags}, True

        if name == "yaanl_intervene_trace":
            tdict = args["trace"]
            events = tuple(
                TraceEventRecord(
                    logical_seq=e["logical_seq"],
                    unit_id=e["unit_id"],
                    node_id=e["node_id"],
                    kind=e["kind"],
                    input_hash=e["input_hash"],
                    output_hash=e["output_hash"],
                    seam_id=e.get("seam_id"),
                    tensor_path_ref=e.get("tensor_path_ref"),
                    kv_cache_ref=e.get("kv_cache_ref"),
                    carrier_prov=e.get("carrier_prov"),
                    payload_snapshot=e.get("payload_snapshot"),
                )
                for e in tdict["events"]
            )
            trace = ExecutionTrace(
                trace_id=tdict["trace_id"],
                bundle_fingerprint=tdict["bundle_fingerprint"],
                determinism_grade=tdict["determinism_grade"],
                events=events,
                parent_branch=tdict.get("parent_branch"),
                branch_point_seq=tdict.get("branch_point_seq"),
            )
            patched = args.get("patched_value")
            res = intervene_at_seam(
                trace,
                args["seam_id"],
                patched_value=patched,
                downstream_recompute=(
                    (lambda val, kv: ({"recomputed_from": val}, "cas://tensors/rebuilt", "cas://kv/rebuilt_down"))
                    if patched is not None
                    else None
                ),
            )
            return {
                "status": "OK",
                "cache_reused": res.cache_reused,
                "invalidated_kv_refs": list(res.invalidated_kv_refs),
                "new_kv_cache_ref": res.new_kv_cache_ref,
                "trace": res.trace.to_dict(),
            }, False

        return {"status": "FAILED", "error": f"Unknown tool: {name}"}, True


def serve_stdio() -> None:
    """Run newline-delimited JSON-RPC 2.0 MCP server over stdin/stdout."""
    server = YAANLMCPServer()
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}}
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
            continue

        resp = server.handle_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    serve_stdio()
