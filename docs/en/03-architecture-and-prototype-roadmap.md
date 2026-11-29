# Conceptual Architecture & Phased Prototype Roadmap

- **Document Status**: `BASELINE / LIVING ROADMAP`
- **Version**: `1.0`
- **Authoritative Edition**: English (`docs/en/03-architecture-and-prototype-roadmap.md`)

> **Notice**: This document establishes the conceptual system architecture derived from [Requirements Baseline v1.0](./01-requirements-baseline-v1.0.md) and defines the phased engineering roadmap and prototype workspace layout. Detailed language syntax, IR schemas, and implementation tech stacks will be resolved in dedicated Design RFCs (`docs/rfcs/`).

---

## 1. End-to-End Pipeline Architecture

ANL enforces strict separation between multi-modal intent entry, formal language representation, hybrid compilation, and production runtime governance:

```text
+-----------------------+
|   X-Modal Inputs      |  Human Natural Language / Legacy Source / Binaries / MCP / APIs
+-----------------------+
            |
            v
+-------------------------------------------------------------------------+
|  LAYER 4: External Interface Toolchain (Independent Evolution)          |
|   [Cognitive Alignment Module]  <-->  [Protocol / FFI / MCP Adapters]   |
|   (May run frontier LLMs; approximates intent; iterates independently)  |
+-------------------------------------------------------------------------+
            |
            |  === Engineering Handoff Gate ===
            |  (100% Syntactically & Statically Valid ANL Program)
            v
+-------------------------------------------------------------------------+
|  LAYER 1: ANL Language Core & Programming Toolchain                     |
|   [Immutable Specification Layer]  +  [Mutable Implementation Layer]    |
|   - Formalizable Deterministic Kernel                                   |
|   - Explicit Stochastic Primitive (Seeded Replay / Bounded Sampling)    |
|   - Explicit Assertions, Exceptions & Deterministic Cleanup             |
|   - Explicit Memory Container Types (Exact / Working / Semantic / Trace)|
+-------------------------------------------------------------------------+
            |
            v
+-------------------------------------------------------------------------+
|  LAYER 2: Hybrid AOT Compiler & Multi-Carrier Assembler                 |
|   [Static Verifier & Purity Classifier (Tier A / B / C)]                |
|   [Deterministic Codegen --> Native Machine Code / WASM]                |
|   [Carrier Assembler --> Hardcode | KG/RAG | LoRA | Distilled Sub-Model]|
|   [Overlay Precedence Enforcer] + [Dual-Axis Version Locker]            |
|   [Cross-Generation Recompiler & Semantics-Preserving Rewriter]         |
+-------------------------------------------------------------------------+
            |
            v
+-------------------------------------------------------------------------+
|  LAYER 2 (Runtime) + LAYER 3 (Stdlib & Engineering Suite)               |
|   [Deterministic Target Runtime]   [Explicit Memory Container Library]  |
|   [Trace Replay & Provenance]      [Retries / Saga / Sandbox / Budgets] |
+-------------------------------------------------------------------------+
```

---

## 2. Composite Carrier Assembly & Release Model

To balance **iteration speed** against **runtime efficiency and energy cost** (`T1`), the compiler toolchain supports layered carrier assembly with strict precedence:

```text
Priority (Highest -> Lowest)
  1. Explicit Hardcoded Logic        (Minor/Patch hotfix, zero inference cost, 100% deterministic)
  2. External KG / Rule Overlay      (Frequent knowledge updates, structured lookup)
  3. Distilled / Fine-Tuned Matrix   (Major release optimization, compact low-energy inference)
  4. Base Model Inference            (Open-domain fallback within declared Tier C boundaries)
```

- **Dev Mode**: Fast feedback loop bypassing heavy weight distillation; validates contracts, deterministic paths, and assertions immediately.
- **Release Mode**: Assembles optimal cost/latency carriers (including major-version distillation or sub-matrix training where justified) and locks the **Dual-Axis Version Manifest**.

---

## 3. Phased Delivery Roadmap (`2.3` Resolution)

While the Requirements Baseline defines the complete target vision, engineering execution is intentionally staged so each phase delivers a verifiable vertical slice:

### Phase 1 — Core Formal Loop & Minimal Prototype (MVP)
- **Design Milestone**: Freeze `RFC-0001` (AI-Native Cognitive Paradigm & Core Language Characteristics) and `RFC-0002` (Core Grammar, Type System & Canonical IR).
- **Engineering Scope**:
  - Formal parser, static type/contract checker, and Purity Classifier (Tier A/B/C).
  - Deterministic kernel compilation with Tier A degeneration to traditional native/machine execution.
  - Explicit Stochastic Primitive (Seeded Replay + Bounded Sampling) and `assert` / `Exception` / deterministic cleanup semantics.
  - Sequential & DAG execution composition.
  - Foundational Memory Containers (`ExactStore`, `WorkingBuffer`, `TraceLog`).
  - Basic Deterministic Trace & Provenance logging + Dual-Axis Version Manifest format.

### Phase 2 — Multi-Carrier Assembly, Engineering Suite & Interface MVP
- **Design Milestone**: Carrier Assembly IR, Overlay Precedence Spec, Engineering Governance Spec, Interface Handoff Protocol.
- **Engineering Scope**:
  - Pluggable carrier compilation supporting Hardcode + KG/RAG + Adapter/LoRA attachment with enforced Overlay Precedence.
  - `SemanticMemory` / `GraphMemory` containers with measurable capability boundary profiles ($L_{\text{eff}}$, Recall@K).
  - Layer 3 Engineering Suite: Retry/Saga compensation patterns, least-privilege sandbox for MCP/API calls, budget circuit breakers, audit reporting.
  - Layer 4 Interface Toolchain MVP: Natural-language cognitive alignment adapter + MCP/API bridge targeting the Engineering Handoff Gate.

### Phase 3 — Composite Distillation, Concurrency & Cross-Generation Rewriting
- **Design Milestone**: Major/Minor Composite Release Pipeline, Concurrent & Durable Execution Semantics, Program Rewriting Equivalence Spec.
- **Engineering Scope**:
  - Full major-version distillation + minor-version KG/hardcoded overlay workflow.
  - Multi-sub-model concurrency, asynchronous coordination, and durable checkpoint/resume execution.
  - Automated cross-model/cross-framework **Semantics-Preserving Rewriting** validated against locked Specifications (`C4`) and regression suites.

---

## 4. Prototype Workspace Structure

The `prototype/` directory provides an experimental engineering workspace aligned with the four-layer architecture. In accordance with [Governance & Prototype Volatility Policy](./00-governance-and-process.md), **all prototype modules are subject to complete redesign, rewrite, or replacement** as Design RFCs mature.

```text
prototype/
├── README.md        # Prototype rules, status index & module lifecycle table
├── core/            # Layer 1: ANL Language Core parser, IR, type & formal verifier prototypes
├── compiler/        # Layer 2: Hybrid AOT compiler, carrier assembler, runtime & trace prototypes
├── stdlib/          # Layer 3: Explicit memory containers & engineering governance suite prototypes
└── interface/       # Layer 4: Multi-modal cognitive alignment & protocol adapter (MCP/API) prototypes
```

---

## 5. Immediate Next Step (Entering Stage 4: Design)

With Requirements Baseline `v1.0` frozen, the next structured Discussion → Review → Resolution cycle is:

- **`RFC-0001`: AI-Native Cognitive Paradigm & Core Language Characteristics**
  - Formally characterize LLM/AI inference strengths and bottlenecks.
  - Derive the first-principles ANL language design axioms (syntax structure, context locality, specification-first layout, explicit dataflow/control-flow organization, and in-model iterative editing ergonomics).
  - Resolve deferred item `C5` (whether lightweight trusted/untrusted markers and budget interrupt primitives belong in the Language Core).
