# Conceptual Architecture & Phased Prototype Roadmap

- **Document Status**: `BASELINE / DESIGN COMPLETE`
- **Version**: `1.1` *(Updated upon acceptance of `RFC-0001`–`RFC-0006`)*
- **Authoritative Edition**: English (`docs/en/03-architecture-and-prototype-roadmap.md`)

> **Notice**: This document establishes the unified four-layer architecture consolidated from [Requirements Baseline v1.0](./01-requirements-baseline-v1.0.md) and accepted Design RFCs [`RFC-0001`–`RFC-0006`](../rfcs/README.md), and defines the phased engineering roadmap and prototype workspace layout for **Stage 5 (Execution)** and **Stage 6 (Implementation)**.

---

## 1. End-to-End Pipeline Architecture

YAANL enforces strict separation between multi-modal intent entry, formal language representation, hybrid compilation, and production runtime governance:

```text
+-----------------------+
|   X-Modal Inputs      |  Human Natural Language / Legacy Source / Binaries / MCP / APIs
+-----------------------+
            |
            v
+-------------------------------------------------------------------------+
|  LAYER 4: External Interface Toolchain (RFC-0005 — Independent)         |
|   [4A: Cognitive Alignment & Human Debug Feedback (yaanl.debug_feedback)]|
|   [4B: Protocol/MCP/Binary Bridges + Record/Replay Stubs + Control MCP] |
+-------------------------------------------------------------------------+
            |
            |  === Engineering Handoff Gate (yaanl.handoff/v1) ===
            |  (100% Syntactically & Statically Valid YAANL; Zero Holes)
            v
+-------------------------------------------------------------------------+
|  LAYER 1: YAANL Language Core (RFC-0001, RFC-0002 v1.2)                 |
|   [Immutable Spec] + [@ai-hint] + [Mutable Atomic SSA Impl] + [@doc]    |
|   - Formalizable Deterministic Kernel & Refinement Types                |
|   - Explicit Stochastic Primitive (infer.seeded / infer.sample)         |
|   - Functional Exceptions (assert / try-catch-finally)                  |
|   - Open Memory Trait Handles + atomic(...) + Structured par ... join   |
+-------------------------------------------------------------------------+
            |
            v
+-------------------------------------------------------------------------+
|  LAYER 2: Hybrid AOT Compiler & Deterministic Runtime (RFC-0003, 0004)  |
|   [Static Verifier & Purity Classifier (Tier A / B / C)]                |
|   [Deterministic Lowering --> Rust / LLVM Native / WASM32]              |
|   [Orthogonal Carrier ABI (Hit / Miss / Reject) + Overlay Precedence]   |
|   [Dual-Axis Bundle (.yaanlb) + Core Determinism Grades (D0 / D1 / D2)] |
|   [Neutral Recompile / Rewrite Tooling + Primitive Event Bus]           |
+-------------------------------------------------------------------------+
            |
            v
+-------------------------------------------------------------------------+
|  LAYER 3: Stdlib, Business Suites & .yaanlp Ecosystem (RFC-0004, 0006)  |
|   [Open 4-Axis Memory Containers (Exact/Trace/Working/Semantic/Latent)] |
|   [Composable Carrier Topologies (OverlayChain/VerifyCascade/Consensus)]|
|   [Pluggable Observability (jlog-yaanl) + Saga + Sandbox + yaanl.lock]  |
+-------------------------------------------------------------------------+
```

---

## 2. Composite Carrier Assembly & Cost-Balanced Release Model (`RFC-0003`, `RFC-0006`)

Layer 2 supplies the uniform **`Hit / Miss / Reject`** single-carrier ABI, deterministic overlay precedence, and VRAM lazy-mount policies (`eager`, `lazy`, `on_demand_swap`). Layer 3 suites and AI programmers freely compose and benchmark topologies (`OverlayChain`, `VerifyCascade`, `ConsensusVote`, `ShadowCompare`) before locking the production configuration.

```text
Deterministic Overlay Precedence (Highest -> Lowest)
  1. L1 Explicit Hardcoded Logic        (Hotfix, zero inference cost, 100% deterministic)
  2. L2 External KG / Rule Overlay      (Frequent knowledge updates, structured lookup)
  3. L3 Distilled / Fine-Tuned Matrix   (Major release optimization, compact low-energy inference)
  4. L4 Base Model Inference            (Open-domain fallback within declared Tier C boundaries)
```

- **`dev` Mode**: Fast feedback loop bypassing heavy weight distillation; validates contracts, deterministic paths, and assertions immediately.
- **`hotfix` Mode**: Reuses frozen Major Release L3 weights; incrementally rebuilds L1 hardcoded or L2 KG overlay patches in seconds.
- **`release` Mode**: Full cost-optimal assembly including major-version distillation/sub-matrix training, fidelity gating, and Dual-Axis Bundle certification (`yaanl.bundle/v1`).

---

## 3. Phased Delivery Roadmap (`2.3` Resolution)

While all six Design RFCs (`RFC-0001`–`RFC-0006`) define the complete target architecture, engineering execution is intentionally staged into verifiable vertical slices (using scenarios from [Scenarios & Application Guide](./04-scenarios-and-application-guide.md) as golden test fixtures):

### Phase 1 — Core Formal Loop & Minimal End-to-End Prototype (MVP)
- **Specs Covered**: `RFC-0001`, `RFC-0002 (v1.2)`, core subsets of `RFC-0003` & `RFC-0004`.
- **Engineering Scope**:
  - `prototype/core/` (Python): LL(1) parser, bijective `.yaanl ↔ yaanl.ir/v1` round-tripper, metadata-excluding `logical_hash`, static SSA/Type/Domain/Purity checker, `yaanl.diag/v1` structured emitter, and SMT contract hook (Z3).
  - `prototype/compiler/` (Python → Rust): Tier A deterministic lowering from `yaanl.ir/v1` to standalone Rust → native binary / WASM32 (zero AI runtime), plus `yaanl.bundle/v1` Dual-Axis Manifest generation and mock `Hit/Miss/Reject` carrier ABI.
  - `prototype/stdlib/`: Foundational memory containers (`ExactStore`, `WorkingBuffer` with $L_{\text{eff}}$ overflow checks, `TraceLog`), `atomic(...)` staged rollback runtime, `yaanl.trace/v1` trace recorder, and Primitive Event Bus.

### Phase 2 — Multi-Carrier Assembly, `.yaanlp` Packages, Engineering Suites & Interface MVP
- **Specs Covered**: Full `RFC-0003`, `RFC-0004`, `RFC-0005`, core `RFC-0006`.
- **Engineering Scope**:
  - Pluggable L1/L2/L3 carrier builds (`dev` / `hotfix` / `release`), `OverlayChain` & `VerifyCascade` Layer 3 combinators, `SemanticMemory` / `GraphMemory` with measurable bounds.
  - `.yaanlp` package builder, `Spec-Only` stubs, `yaanl.lock` dual-axis resolver, WASM/WIT plugin bridge, and sample `jlog-yaanl` observability package subscribed to the Event Bus.
  - `prototype/interface/`: `yaanl.handoff/v1` validator, MCP/REST `ToolRef` bridges with mandatory Record-and-Replay I/O stubs, and MCP Toolchain Control Plane with `ESCALATE_TO_ALIGNMENT`.

### Phase 3 — Composite Distillation, Structured Concurrency & Cross-Generation Rewriting
- **Specs Covered**: Advanced `RFC-0003`, `RFC-0004`, `RFC-0005`, `RFC-0006`.
- **Engineering Scope**:
  - Full major-version distillation + minor-version KG/hardcoded hotfix pipeline with `on_demand_swap` VRAM lazy mounting.
  - Structured deterministic `par ... join` concurrency with `logical_seq` replay and `LatentMemory` persistent KV-Cache / fast-weight integration under `D0` determinism.
  - End-to-end human multi-modal debug feedback workflow (`yaanl.debug_feedback/v1` Path A & Path B) and automated `yaanl rewrite` verified against locked `spec_hash` and regression equivalence suites.

---

## 4. Prototype Workspace Structure

The `prototype/` directory provides an experimental engineering workspace aligned with the four-layer architecture. In accordance with [Governance & Prototype Volatility Policy](./00-governance-and-process.md), **all prototype modules are subject to complete redesign, rewrite, or replacement** during iteration.

```text
prototype/
├── README.md        # Prototype rules, status index & module lifecycle registry
├── core/            # Layer 1: RFC-0002 v1.2 parser, Canonical IR, verifier & diagnostics (Python MVP)
├── compiler/        # Layer 2: RFC-0003 Rust/WASM lowering, carrier ABI, Dual-Axis bundle & runtime
├── stdlib/          # Layer 3: RFC-0004/0006 memory containers, atomic runtime, Event Bus & suites
└── interface/       # Layer 4: RFC-0005 handoff gate, MCP/ToolRef record-replay stubs & debug loop
```

---

## 5. Immediate Next Step (Entering Stage 5: Execution & Stage 6: Implementation)

With **Stage 4 (Design)** formally complete across all six accepted RFCs (`RFC-0001`–`RFC-0006`), the project is ready to enter **Stage 5 (Execution Planning)** and **Stage 6 (Phase 1 Vertical Slice Implementation)**:

1. Produce a concrete **Phase 1 Execution Plan** breaking down `prototype/core/` and `prototype/compiler/` milestones and acceptance tests anchored on **Scenario 1 (Tier A pure lowering)** and **Scenario 2 (Hybrid risk unit)** in [`04-scenarios-and-application-guide.md`](./04-scenarios-and-application-guide.md).
2. Implement and verify the `prototype/core/` Python parser + bijective `yaanl.ir/v1` + static checker + `yaanl.diag/v1` first to empirically stress-test `RFC-0002 v1.2` before building downstream layers.
