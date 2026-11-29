# RFC-0005: Multi-Modal Interface Toolchain, Engineering Handoff Gate & Human/AI Closed-Loop Workflows

- **RFC ID**: `RFC-0005`
- **Status**: `ACCEPTED`
- **Version**: `1.0`
- **Authoritative Edition**: English (`docs/rfcs/RFC-0005-interface-toolchain-handoff.md`)
- **Companion Chinese Edition**: [`docs/zh/rfcs/RFC-0005-interface-toolchain-handoff.md`](../zh/rfcs/RFC-0005-interface-toolchain-handoff.md)
- **Depends On**: [`RFC-0001`](./RFC-0001-ai-native-cognitive-paradigm.md), [`RFC-0002 (v1.2)`](./RFC-0002-core-grammar-type-system-ir.md), [`RFC-0003`](./RFC-0003-hybrid-aot-compiler-carriers.md), [`RFC-0004`](./RFC-0004-memory-contracts-trace-provenance.md)
- **Requirements Covered**: `I1` (Multi-Modal Adaptation & Cognitive Alignment), `T4` (Interface Attribution), `A8`–`A10` (AI Self-Driving & Human-in-the-Loop Debug Workflows)
- **Resolved Date**: `2026-11-29`

---

## 1. Strict Layer-4 Boundary & Internal Dual-Sublayer Architecture

Layer 4 (External Interface Toolchain) is **explicitly outside the YAANL Language Core (Layer 1)**. It evolves on its own release cadence and may invoke frontier foundation models independently of the compact compiled carriers executing inside Layer 2.

```text
[External Multi-Modal World]
  Human Natural Language / Docs / Legacy Source / Binaries / REST·gRPC / MCP·A2A
        │                                                            ▲
        v                                                            │
+--------------------------------------------------------------------+----+
| Sub-Layer 4A: Cognitive Alignment & Intent Approximation                |
|  - Multi-modal / NL requirements --> Candidate YAANL Spec + @ai-hint    |
|  - Legacy source --> Spec Extraction & Strangler Rewrite                |
|  - Human Debug Feedback --> State Patch OR Spec/Code Evolution          |
+-------------------------------------------------------------------------+
        │  === Engineering Handoff Gate (yaanl.handoff/v1) ===
        │  (100% Syntactic & Static Type/Contract Validity; Zero Holes)
        v
+-------------------------------------------------------------------------+
| Layers 1–3: YAANL Language Core, Hybrid AOT Compiler, Runtime & Stdlib  |
+-------------------------------------------------------------------------+
        ^                                                            │
        │ Inbound Invocation                                         v Outbound ToolRef Calls
+-------------------------------------------------------------------------+
| Sub-Layer 4B: Deterministic Protocol Bridges & Control Plane            |
|  - Inbound: Typed UI/CLI Validator, SDK/FFI/WASM Host, Auto-MCP Server  |
|  - Outbound: MCP / REST / Legacy Binary Wrappers + Record/Replay Stubs  |
|  - Self-Driving Control Plane (MCP / JSON-RPC) + Convergence Guardrails |
+-------------------------------------------------------------------------+
```

---

## 2. Engineering Handoff Gate Protocol (`yaanl.handoff/v1`)

While natural-language Cognitive Alignment (Sub-Layer 4A) is inherently an iterative approximation of business intent (`1.6`, `2.2`), **every artifact crossing into Layer 1/2 MUST pass the deterministic Engineering Handoff Gate**:

### 2.1 Build-Time Code / Spec Handoff
- `100%` pass on `RFC-0002` syntactic parsing and static type/domain/purity well-formedness.
- Zero unresolved `Typed Holes` (ambiguous business questions remain in `NEEDS_ALIGNMENT` inside Sub-Layer 4A and never enter Layer 2 compilation).
- Mandatory **`alignment_provenance`** envelope attached to every handoff:
  ```json
  {
    "handoff_version": "yaanl.handoff/v1",
    "handoff_kind": "SPEC_UPDATE | FULL_UNIT | RUNTIME_STATE_PATCH",
    "source_modality": "natural_language | multimodal_doc | legacy_source | human_debug_feedback",
    "alignment_model": "<model-id-and-version>",
    "source_snapshot_hash": "sha256:<raw-input-or-dialogue-hash>",
    "origin_trace_ref": "tr_01J... (optional, populated on debug feedback)"
  }
  ```
  This envelope anchors `RFC-0004`'s `INTERFACE_ALIGNMENT` fault-attribution domain end-to-end.

### 2.2 Runtime Inbound Validation Gate
- External unstructured payloads (chat text, HTTP JSON, MCP tool arguments) are parsed, validated, and coerced strictly inside Sub-Layer 4B into the target YAANL unit's exact static `Spec` input types (`Record`, `Sum`, refinement predicates).
- Malformed inputs fail cleanly at the Layer 4 boundary with structured errors and never enter the YAANL deterministic kernel unvalidated.

---

## 3. Bidirectional Protocol Bridges & Mandatory Record-and-Replay I/O Stubs

### 3.1 Inbound & Outbound Interoperability
- **Inbound Driving**:
  - Compiled `.yaanlb` bundles expose typed bindings for traditional programs (Rust/C FFI, WASM Component Model, REST/gRPC) and automatically project YAANL `Spec` signatures into **MCP Server Tools** / **A2A Agent Cards**.
- **Outbound Legacy & Protocol Integration**:
  - **Black-Box Wrapping (`ToolRef<In, Out>`)**: External MCP tools, REST/gRPC APIs, and compiled legacy binaries are wrapped into strongly typed `effect` `ToolRef` stubs (auto-generated from MCP JSON Schema / OpenAPI / Protobuf / WIT).
  - **White-Box Strangler Migration**: Legacy source codebases are analyzed by Sub-Layer 4A to extract locked `Spec` contracts and regression suites, then incrementally rewritten into native YAANL units by AI-Native programmers.

### 3.2 Mandatory Record-and-Replay Outbound I/O Stubs (Protecting `T2` & `A9`)
External APIs, MCP tools, and binaries are live, non-deterministic, and often carry irreversible real-world side effects. Therefore, every Sub-Layer 4B outbound `ToolRef` adapter MUST implement a **Record-and-Replay Stub**:
- **Live Execution**: Records `(tool_ref, request_hash, response_bytes, status, logical_seq)` into `yaanl.trace/v1`.
- **Debug Replay (`yaanl replay`)**: By default, serves recorded response snapshots directly from the trace—guaranteeing **`100%` replay determinism with zero repeated external side effects**.
- **Live Regression Mode (`--live-io`)**: Opt-in flag to re-execute real outbound calls explicitly during live integration testing.

---

## 4. AI Toolchain Self-Driving Control Plane & Unsat/Oscillation Escalation

To enable autonomous AI-Native engineering loops, the full YAANL toolchain (`parse`, `verify`, `build`, `replay`, `inspect`, `recompile`, `rewrite`) is exposed via a uniform, machine-consumable **Toolchain Control Plane** (supporting **MCP** and **JSON-RPC**).

### Convergence & Unsatisfiability Guardrail
If Sub-Layer 4A emits a `Spec` containing contradictory business requirements (Unsatisfiable Spec), an autonomous AI programmer iterating on `Impl` can never satisfy the SMT verifier. The Control Plane enforces a deterministic guardrail:
- If the verifier proves `Spec` unsatisfiable (`E_SPEC_UNSAT`), OR if `K` consecutive automated patches against the same `contract_id` fail to converge / oscillate across previously visited `logical_hash` states:
- The Control Plane halts the autonomous coding loop and emits **`ESCALATE_TO_ALIGNMENT`** with the minimal failing `yaanl.diag/v1` counterexample packet, routing control back to Sub-Layer 4A to revise the business specification.

---

## 5. Human-in-the-Loop Multi-Modal Business Debug & Iteration Workflow

AI self-driving workflows MUST coexist seamlessly with **human business debugging and intervention**, where humans interact using natural language, annotated documents, or other multi-modal inputs—naturally cycling back into cognitive alignment, requirement approximation, and code iteration.

### 5.1 Debug Context Feedback Envelope (`yaanl.debug_feedback/v1`)
When a human pauses execution at an `InterventionGate` seam or reviews a past run (optionally rendered via a pluggable `tool.project(frame, projector)` from `RFC-0004`), the workflow toolchain captures a self-contained feedback packet combining:
- Exact execution anchor: `(trace_id, seam_id, logical_seq, bundle_fingerprint)`
- Four-way provenance slice (`yaanl.prov/v1`)
- Human multi-modal intervention input (natural language instruction, screenshots, policy tables, etc.)

### 5.2 Dual-Path Human Intervention Workflow

```text
[Human Multi-Modal Intervention at Seam / Post-Run Debug]
       │
       v  (Packages yaanl.debug_feedback/v1)
[Sub-Layer 4A: Intent Classification & Alignment]
       │
       ├── Path A: Ephemeral Runtime Override (Fix THIS run only)
       │     1. Translate human NL instruction --> typed StateFrame patch
       │     2. Validate via Engineering Handoff Gate (yaanl.handoff/v1)
       │     3. Inject patch at seam --> fork immutable trace branch (RFC-0004),
       │        invalidate stale downstream KV-Cache, resume execution
       │
       └── Path B: Permanent Requirement Approximation & Code Evolution
             1. Route back to Cognitive Alignment to refine Spec / test cases
             2. Pass updated Spec through Engineering Handoff Gate
             3. Drive AI-Native Programmer to iterate Impl + hotfix/release build (RFC-0003)
             4. Verify fix via deterministic replay regression against original failing trace
```

- **Unified Audit Trail**: Both Path A (ephemeral trace branch) and Path B (new Program Axis version + `alignment_provenance`) maintain `100%` unbroken provenance back to the triggering execution trace and human feedback snapshot.
