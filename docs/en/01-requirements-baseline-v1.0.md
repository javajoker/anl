# Requirements Baseline Resolution v1.0

- **Document Status**: `RESOLVED / BASELINE`
- **Version**: `1.0`
- **Authoritative Edition**: English (`docs/en/01-requirements-baseline-v1.0.md`)
- **Lifecycle Stage Completed**: Discussion → Review → **Resolution** → Design (`RFC-0001`–`RFC-0006` ACCEPTED)
- **Next Stage**: Stage 5 (Execution Planning) & Stage 6 (Prototype Implementation) — see [Scenarios & Application Guide](./04-scenarios-and-application-guide.md)

---

## 1. Mission & Strategic Objective

Design and build **YAANL (Yet Another AI-Native Language)**—a rigorous, unambiguous, formally verifiable programming language and supporting toolchain designed from first principles around **AI/LLM inference and reasoning characteristics** rather than human working-memory habits.

YAANL separates **formal deterministic computation** from **explicitly declared probabilistic neural computation**, enabling hybrid Ahead-of-Time (AOT) compilation into high-efficiency, low-energy, reproducible execution artifacts—ranging all the way down to pure traditional machine code in deterministic scenarios—while supporting multi-modal alignment interfaces and cross-generation model migration as cleanly decoupled toolchains.

---

## 2. Four-Layer System Boundary Model

To prevent conceptual entanglement between language semantics, compiler mechanics, application frameworks, and multi-modal interfaces, the YAANL ecosystem is strictly partitioned into **four independent layers**:

```text
[X-Modal Inputs]
  (Natural Language / Legacy Code / Binaries / MCP / APIs)
          |
          v
+-----------------------------------------------------------------------+
| Layer 4: External Interface Toolchain (Independent Evolution)         |
|  - Cognitive Alignment & Intent Approximation (may use full LLMs)     |
|  - Protocol / FFI / Binary / MCP Adaptation                           |
+-----------------------------------------------------------------------+
          |  Engineering Handoff Gate: 100% syntactically & statically valid YAANL
          v
+-----------------------------------------------------------------------+
| Layer 1: YAANL Language Core (Analogy: Java Language Specification)   |
|  - Rigorous Unambiguous Syntax & Formalizable Deterministic Kernel    |
|  - AI-Native Structural Organization (First-Principles Design)        |
|  - Explicit Stochastic Primitive & Exception/Assertion Primitives     |
|  - Separation of Immutable Specification & Mutable Implementation     |
+-----------------------------------------------------------------------+
          |
          v
+-----------------------------------+  +--------------------------------+
| Layer 2: Compiler & Runtime       |  | Layer 3: Stdlib & Eng. Suite   |
| (Analogy: javac + JVM)            |  | (Analogy: JDK + Spring Boot)   |
|  - Hybrid AOT Compilation         |  |  - Explicit Memory Containers  |
|  - Multi-Carrier Cost Assembly    |  |    (Analogy: Set / Map / List) |
|  - Deterministic Target Execution |  |  - Retries, Saga/Compensation  |
|  - Dual-Axis Versioning & Replay  |  |  - Sandbox, Auth, Quotas, Audit|
|  - Cross-Model Recompile/Rewrite  |  |  - Long-Running Orchestration  |
+-----------------------------------+  +--------------------------------+
```

> **Boundary Principle**: The External Interface Toolchain (Layer 4) and the Engineering Suite (Layer 3) are **not** part of the YAANL Language Core (Layer 1). Each layer evolves at its own cadence and may use different underlying model technologies (e.g., Layer 4 may invoke frontier foundation models for cognitive alignment, while Layer 2 executes compact compiled machine code paired with lightweight carriers).

---

## 3. Normative Requirements Matrix (Qualitative & Quantitative)

### Layer 1: YAANL Language Core (`C1`–`C5`)

#### `C1` — Rigorous Syntax & Formally Verifiable Core
- **Qualitative Definition**:
  - The language grammar and deterministic core semantics shall be strictly rigorous and free of syntactic or semantic ambiguity.
  - The deterministic kernel—comprising static syntax, type system, deterministic control flow, pure symbolic computation, explicit pre/post-conditions, assertions, and state-machine invariants—shall support mathematical formal verification.
  - **Formal Verification Scope Boundary**: Mathematical formal verification covers the deterministic kernel and contract boundaries; it explicitly excludes natural-language cognitive alignment quality (Layer 4) and internal parameter computations inside probabilistic neural primitives.
- **Quantitative Acceptance Criteria**:
  - Syntactic grammar ambiguity = `0` (provably unambiguous formal grammar).
  - Formal verification coverage of the deterministic core specification = `100%`.

#### `C2` — First-Principles AI-Native Language Characteristics
- **Qualitative Definition**:
  - Language syntax, modularity, and structural organization shall be derived from first principles to align with AI/LLM reasoning and inference characteristics (e.g., attention mechanics, autoregressive generation efficiency, explicit local context, in-model iterative programming and engineering control), rather than human working-memory conventions.
  - Existing human programming languages may be studied solely as conceptual references; the resulting design shall **not** be judged by similarity to or comparative benchmarking against legacy human languages. Once designed and resolved, implementation shall strictly follow the specification.
- **Quantitative Acceptance Criteria**:
  - Compliance with the resolved AI-Native Language Design Characteristics checklist (to be frozen in `RFC-0001`) = `100%`.
  - Establish an **intrinsic self-benchmarking suite** measuring version-over-version (`v(n)` vs. `v(n+1)`) improvements in verified goal completion rate, generation cost, and execution efficiency.

#### `C3` — Explicit Stochastic Primitives & Hallucination Exception Semantics
- **Qualitative Definition**:
  - Neural/probabilistic inference shall never leak implicitly into deterministic code. Whenever a business module permits probabilistic confidence, neural inference shall be invoked through an explicit language primitive (conceptually analogous to `Math.random()`).
  - The stochastic primitive shall support **two explicit operating modes**:
    1. **Seeded Deterministic Replay Mode**: bound to a fixed seed and target environment fingerprint for exact reproducibility and auditing.
    2. **Bounded Stochastic Sampling Mode**: explicitly bounded sampling space/budget and confidence threshold for exploratory or consensus workflows.
  - Runtime hallucination detection and handling shall be modeled through first-class assertion, exception, and audit hook primitives (conceptually analogous to `assert` / `Exception`), enabling deterministic handling policies (audit report, halt, throw, fallback).
  - **Consistency vs. Correctness Rule**: A compiled program that reproducibly exhibits a hallucination `100%` of the time under identical conditions is **execution-consistent**; resolving such semantic defects belongs to program versioning and iterative software maintenance, not compiler ambiguity.
  - **Deterministic Unwinding Guarantee**: When an exception or assertion failure occurs, control-flow unwinding and resource/state cleanup within the language core must be deterministic so that Layer 3 engineering suites can reliably build transaction compensation and rollback mechanisms.
- **Quantitative Acceptance Criteria**:
  - Implicit (undeclared) probabilistic execution in deterministic blocks = `0`.
  - Deterministic control-flow cleanup and exception dispatch consistency = `100%`.
  - Unhandled hallucination assertion breaches falling outside defined exception/audit paths = `0`.

#### `C4` — Separation of Specification & Implementation
- **Qualitative Definition**:
  - YAANL programs shall structurally separate **immutable, model-agnostic Specifications** (formal contracts, type signatures, invariants, behavioral verification suites) from **mutable, model-targeted Implementations**.
  - This separation serves as the formal semantic anchor for iterative bug fixing, compiler optimization, and cross-generation program rewriting (`T3`).
- **Quantitative Acceptance Criteria**:
  - Any implementation rewrite or recompilation targeting a new model or framework must pass `100%` of the locked Specification's static and formal checks.

#### `C5` — Language-Level Primitive Security *(Status: RESOLVED in [`RFC-0001`](../rfcs/RFC-0001-ai-native-cognitive-paradigm.md))*
- **Qualitative Definition**:
  - Security responsibilities are partitioned across four tiers:
    1. **Language Primitive Security** *(Resolved in `RFC-0001`)*: Follows the minimalist `try-catch` functional-exception paradigm—retaining minimal functional exception hooks and optional formal bound annotations in the Language Core, without imposing rigid universal security/taint policies into core syntax. How to validate inputs, enforce bounds, and handle exceptions is left flexibly to the programmer / AI-native programmer.
    2. **Runtime & Engineering Suite Security** *(In Scope — `E2`)*: Tool/MCP least-privilege sandboxing, capability authorization, rate/budget circuit breakers, audit trails.
    3. **Interface Toolchain Security** *(In Scope — `I1`)*: Multi-modal input sanitization, external authentication, protocol boundary checks.
    4. **Product & Business Risk Security** *(Out of Scope)*: Application-specific compliance, domain risk policies.
- **Quantitative Acceptance Criteria**:
  - `100%` of retained functional exception hooks follow deterministic dispatch and cleanup semantics (`C3`, `A6`); no mandatory security-policy lock-in within the Language Core grammar.

---

### Layer 2: Compiler & Runtime (`T1`–`T4`)

#### `T1` — Hybrid AOT Compilation, Multi-Carrier Assembly & Degeneration
- **Qualitative Definition**:
  - Compilation produces a hybrid execution artifact combining **traditional compiled machine code** (for deterministic logic, control flow, and low-energy execution) with **pluggable knowledge and temporal-workflow carriers** assembled by the toolchain for optimal efficiency.
  - Supported physical carrier strategies include, without locking to a single mechanism:
    - Hardcoded deterministic logic / state machines;
    - Retrieval-Augmented Generation (RAG) & Knowledge Graphs (KG);
    - Weight fine-tuning sub-matrices (e.g., LoRA/Adapters) attached to a base model;
    - Standalone distilled sub-models (optionally paired with a base/verifier model).
  - **Composite Versioning & Iteration Strategy**: The toolchain shall support cost-balanced hybrid release patterns—such as distilling weights for major releases while iterating minor/patch releases via KG updates or deterministic hardcoding.
  - **Overlay Precedence Rule**: When multiple carriers are composed simultaneously (e.g., major distilled weights + minor KG/hardcoded patches), the runtime shall enforce a strict, deterministic conflict-resolution hierarchy:
    `Explicit Hardcoded Logic > External KG / Rule Overlay > Distilled / Fine-Tuned Sub-Matrix > Base Model Inference`.
  - **Degeneration Tiers (Static Purity Classification)**:
    - *Tier A (Pure Symbolic)*: Zero neural primitives; `100%` compilable to standalone traditional machine code with zero AI runtime dependency.
    - *Tier B (Closed-Domain Crystallizable)*: Neural carriers confined to closed domains; compilable to machine code + compact solidified carriers without large base-model runtime dependency.
    - *Tier C (Open-Domain Neural)*: Requires open-domain inference; explicitly declares runtime binding to a target model.
- **Quantitative Acceptance Criteria**:
  - Carrier overlay conflict arbitration determinism = `100%`.
  - Tier A pure-symbolic compiled binaries have external AI runtime dependencies = `0`.
  - Release-mode execution latency and energy/compute cost reduction relative to uncompiled base-model execution shall be quantitatively benchmarked and reported per target profile.
  - Distilled/assembled carriers shall meet configured fidelity thresholds ($\ge \tau$) on the program's verification suite before release packaging.

#### `T2` — Same-Model Execution Consistency & Dual-Axis Versioning
- **Qualitative Definition**:
  - Different models (e.g., a 7B model vs. a 400B model) are distinct compilation targets; cross-model output identity is not assumed.
  - For a fixed **Target Environment Fingerprint**—defined as `(Base Model Weight Hash, Carrier/Adapter/KG Version Hash, Inference Engine & Kernel Version, Decoding/Batching Determinism Policy, Seed)`—the compiled artifact shall execute reproducibly without uncontrolled routing or runtime drift.
  - **Dual-Axis Versioning**: Every compiled artifact and execution instance shall lock both:
    1. **Program Axis**: YAANL Specification & Source Code Version;
    2. **Target & Carrier Axis**: Target Environment Fingerprint & Assembled Carrier Versions.
- **Quantitative Acceptance Criteria**:
  - Replay consistency under identical Target Environment Fingerprint, identical inputs, and seeded mode = `100%`.
  - Dual-axis version traceability for every deployed artifact = `100%`.

#### `T3` — Open-Weight Integration, Recompilation & Semantics-Preserving Rewriting
- **Qualitative Definition**:
  - The compiler toolchain shall support open-weight model integration and adapt to changes in underlying model weights or LLM inference frameworks.
  - When weights or frameworks evolve, the toolchain shall support:
    1. **On-Demand Recompilation** of unchanged YAANL source to the new target/carrier layout;
    2. **On-Demand Program Rewriting / Transpilation** that refactors the mutable Implementation layer against the locked Specification (`C4`) to exploit new model capabilities or framework optimizations.
- **Quantitative Acceptance Criteria**:
  - Recompiled or rewritten artifacts must pass `100%` of the locked Specification's formal checks and meet the configured semantic regression equivalence threshold on the program's evaluation suite.

#### `T4` — End-to-End Observability, Trace Replay & Provenance
- **Qualitative Definition**:
  - The native runtime toolchain shall record deterministic execution traces, stochastic invocation snapshots, hallucination assertion/exception logs, and data provenance.
  - Provenance tracking shall enable unambiguous four-way fault attribution: (1) Interface Alignment, (2) Deterministic Program Logic, (3) Compiled Carrier / Distillation Fidelity, or (4) Runtime Stochastic Drift.
- **Quantitative Acceptance Criteria**:
  - `100%` of runtime outputs and state transitions are traceable to either an exact deterministic code location or a specific model/carrier version + input snapshot + seed.

---

### Layer 3: Standard Library & Engineering Suite (`E1`–`E2`)

#### `E1` — Explicit Memory Container Standard Library
- **Qualitative Definition**:
  - Rather than hiding memory management behind opaque automatic runtime heuristics, the standard library shall provide **explicit memory container abstractions** (conceptually analogous to `Set`, `Map`, `List`) for AI programmers to select based on business requirements.
  - Each standard memory container shall declare explicit qualitative and quantitative fidelity contracts—for example:
    - `ExactStore` / `VersionedState`: lossless deterministic storage and retrieval;
    - `TraceLog`: append-only immutable execution history;
    - `WorkingBuffer`: bounded in-model working context explicitly parameterized by target effective context limit $L_{\text{eff}}(M)$;
    - `SemanticMemory` / `GraphMemory`: approximate/semantic retrieval explicitly exposing bounded recall and confidence characteristics.
- **Quantitative Acceptance Criteria**:
  - Exact memory containers (`ExactStore`, `TraceLog`) data fidelity = `100%` (bit-exact).
  - Bounded and approximate memory containers must expose machine-readable quantitative capability boundaries ($L_{\text{eff}}(M)$, capacity caps, Recall@K / confidence bounds) verified at compile time or runtime.

#### `E2` — Engineering Governance & Production Suite
- **Qualitative Definition**:
  - Built atop the Language Core's deterministic exception and cleanup primitives (`C3`), the Engineering Suite (analogous to Spring Boot) provides composable production capabilities:
    - Retry policies, backoff, fallback routing, and Saga/compensation workflows for external side effects;
    - Runtime sandboxing, least-privilege capability authorization for MCP/API/binary tool calls;
    - Compute/token/step budget enforcement and circuit breakers;
    - Audit report generation and long-running durable execution (checkpoint/resume).
- **Quantitative Acceptance Criteria**:
  - Unauthorized tool/capability invocations permitted by the sandbox = `0`.
  - Configured resource/budget hard limits enforced with `100%` compliance.
  - Delivered incrementally across Phases 1–3 ([`03-architecture-and-prototype-roadmap.md`](./03-architecture-and-prototype-roadmap.md)).

---

### Layer 4: External Interface Toolchain (`I1`)

#### `I1` — Multi-Modal Adaptation & Cognitive Alignment
- **Qualitative Definition**:
  - Provides independent, modular interface toolchains bridging external modalities—human natural language, legacy source code, compiled binaries, traditional APIs, and AI protocols (e.g., MCP)—into and out of YAANL.
  - Explicitly decomposed into two distinct sub-capabilities:
    1. **Cognitive Alignment & Intent Approximation**: Iteratively translates ambiguous human or cross-modal inputs toward user intent (may leverage full foundation models independently of compiled execution sub-models). Recognizes that natural-language alignment has no absolute `100%` business perfection; residual requirement discrepancies are resolved through engineering iteration.
    2. **Interaction Implementation**: Deterministic protocol bindings, schema adapters, FFI, and MCP bridges.
- **Quantitative Acceptance Criteria**:
  - **Engineering Handoff Gate**: `100%` of YAANL artifacts emitted by the Interface Toolchain into Layer 1/Layer 2 must pass YAANL syntactic parsing and static type/contract validation prior to compilation or execution.

---

## 4. Explicit Non-Goals (Scope Guardrails)

To prevent architectural sprawl, the following are explicitly declared **out of scope**:

1. **No Cross-Model Open-Semantic Identity**: YAANL does not guarantee identical outputs across different model architectures or parameter scales (e.g., 7B vs. 400B) on open-ended semantic tasks. Consistency is scoped to a fixed Target Environment Fingerprint (`T2`).
2. **No Unchecked Natural-Language Direct Execution**: Free-form natural language is never executed directly by the Language Core; it must always pass through the Layer 4 Interface Toolchain and satisfy the syntactic/static Engineering Handoff Gate.
3. **No Comparative Human-Language Benchmarking Mandate**: YAANL's syntax and paradigm are not designed to mimic or compete against legacy human programming languages on human-centric readability or comparative benchmarks (`C2`).
4. **No Automatic Black-Box Memory Selection**: The runtime does not silently swap between lossless and lossy memory strategies behind the programmer's back; memory selection is explicit via standard containers (`E1`).
5. **No Product-Level Business Risk Governance**: Domain-specific regulatory compliance and product risk design belong to application teams using YAANL, not to the YAANL language specification.

---

## 5. Revision History

| Version | Date | Summary |
| :--- | :--- | :--- |
| `1.0` | `2026-11-29` | Initial frozen Requirements Baseline Resolution after multi-round Discussion and Review. |
| `1.0` *(note)* | `2026-11-29` | Deferred item `C5` formally resolved in [`RFC-0001`](../rfcs/RFC-0001-ai-native-cognitive-paradigm.md); all Design RFCs (`RFC-0001`–`RFC-0006`) accepted. |
