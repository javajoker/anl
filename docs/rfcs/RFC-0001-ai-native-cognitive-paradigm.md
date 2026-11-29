# RFC-0001: AI-Native Cognitive Paradigm & Core Language Characteristics

- **RFC ID**: `RFC-0001`
- **Status**: `ACCEPTED`
- **Version**: `1.0`
- **Authoritative Edition**: English (`docs/rfcs/RFC-0001-ai-native-cognitive-paradigm.md`)
- **Companion Chinese Edition**: [`docs/zh/rfcs/RFC-0001-ai-native-cognitive-paradigm.md`](../zh/rfcs/RFC-0001-ai-native-cognitive-paradigm.md)
- **Requirements Covered**: `C2` (First-Principles AI-Native Characteristics), `C5` (Language-Level Primitive Security Resolution), plus foundational design axioms for `C1`, `C3`, `C4`, `T1`–`T4`, `E1`–`E2`.
- **Resolved Date**: `2026-11-29`

---

## 1. Motivation & First-Principles Foundation

Traditional programming languages were designed around human cognitive constraints: small working memory (~7±2 items), sequential file reading, heavy reliance on implicit lexical scope, deep class inheritance hierarchies, and imperative in-place state mutation.

**YAANL (Yet Another AI-Native Language)** is designed from first principles around the physical and computational characteristics of **AI/LLM inference, autoregressive forward decoding, and machine-driven iterative engineering**—without attempting to mimic or benchmark against legacy human languages (`C2`).

| Computational Dimension | AI / LLM Characteristics | Architectural Consequence for YAANL |
| :--- | :--- | :--- |
| **Generation Direction** | Unidirectional autoregressive forward decoding; retroactively rewriting earlier tokens is costly | Specifications, types, contracts, and dependencies MUST precede implementations (`A1`) |
| **Attention vs. Indirection** | Strong parallel pattern matching within a local context window; sharp degradation across multi-hop indirection | Eliminate file-tree implicit scoping and deep inheritance; adopt atomic self-contained units (`A2`) |
| **State Tracking** | Weak at mentally simulating repeated in-place variable mutation; strong at explicit structural transformations | Immutable Static Single Assignment (SSA) & explicit dataflow in the deterministic kernel (`A3`) |
| **Engineering Iteration Loop** | High-frequency generate → formally verify → patch-by-ID micro-iterations | Addressable canonical semantic graph + structured machine-consumable verifier feedback (`A7`, `A8`) |
| **Forward-Decode Non-Uniqueness** | Autoregressive forward decoding and multi-carrier compilation yield structurally diverse implementations | Embrace goal-satisfying black-box synthesis anchored by white-box contracts and audit seams (`A9`, `A10`) |

---

## 2. Core Language Characteristics (`A1`–`A10`)

Every downstream specification (starting with `RFC-0002`: Core Formal Grammar, Type System & Canonical IR) MUST strictly uphold the following ten normative language characteristics.

### `A1` — Spec-First & Dual-Body Semantic Units
- Every semantic unit consists of a paired **immutable Specification (`Spec`)** and **mutable Implementation (`Impl`)**, with `Spec` strictly preceding `Impl`.
- `Spec` declares input/output types, mathematical pre/post-conditions, static purity tier (`Tier A/B/C`), permitted functional exceptions, and external effects.
- **Rationale**: Activates full formal constraints in the model's attention context *before* autoregressive generation of `Impl`, while providing the immutable verification anchor required by `C1` and `C4`.

### `A2` — Atomic Semantic Units & Flat Explicit Dependency Graph
- YAANL rejects human file/directory implicit scoping and deep object-oriented inheritance hierarchies.
- Programs are organized as globally/project-unique addressable **Atomic Semantic Units**. Each unit header explicitly declares the signatures of its direct dependencies, forming a flat, statically resolvable dependency graph.
- **Rationale**: Minimizes attention-hop depth, guarantees local self-containment for AI programmers, and minimizes edit blast radius during iterative patching.

### `A3` — Immutable SSA & Explicit Dataflow in the Deterministic Kernel
- All intermediate values inside the deterministic kernel follow **Immutable Static Single Assignment (SSA)** semantics connected by explicit input-to-output dataflow. Hidden global mutable state and in-place aliasing mutations are forbidden.
- Any cross-step persistent or mutable state MUST be read and written through explicit Standard Library Memory Containers (`E1`: e.g., `ExactStore`, `WorkingBuffer`, `SemanticMemory`, `TraceLog`).
- **Rationale**: Eliminates error-prone mental simulation of mutated state while mapping directly onto SMT formal verifiers and optimizing native machine-code backends (`T1`).

### `A4` — Strong Static Refinement Types & Zero Implicit Behavior
- All values carry strong static types augmented with **mathematical refinement constraints** (value bounds, cardinality, non-emptiness, structural invariants).
- YAANL enforces **zero implicit type coercion, zero implicit `null`, zero implicit default values, and zero silent failure swallowing**.
- **Rationale**: Eliminates ambiguity (`C1`) and pushes constraint violations deterministically to compile/static-verification time.

### `A5` — Static Explicit Computation Domains & Purity Tiers
- Every unit and expression statically declares its computation domain with strict boundaries:
  1. **`Pure` (Tier A — Symbolic Deterministic)**: Zero stochastic calls, zero external effects; directly compilable/degenerable to standalone traditional machine code (`T1`).
  2. **`Stochastic` (Explicit Probabilistic Domain)**: Invokes explicit neural inference primitives (`C3`, analogous to `Math.random()`), declaring Seeded Replay or Bounded Sampling parameters and associated assertions.
  3. **`Effect` (External & Memory Interaction Domain)**: Declares explicit interactions with memory containers, compiled carriers, or external interfaces.
- **Rationale**: Prevents accidental leakage of probabilistic guesses into deterministic logic and makes purity classification (`Tier A/B/C`) statically decidable.

### `A6` — First-Class Assertions, Functional Exceptions & Deterministic Cleanup
- Detectable anomalies—including contract violations, runtime hallucination drift, resource/step bound breaches, and carrier/tool failures—are modeled as **first-class functional exceptions and assertions** (analogous to `assert` and `try-catch-finally`).
- Exiting any lexical scope via normal completion or functional exception MUST execute **deterministic cleanup/unwinding**, enabling Layer 3 engineering suites (`E2`) to reliably build retries, audit halts, and Saga compensation workflows.
- **Rationale**: Ensures every probabilistic or risky execution boundary has explicit, deterministic engineering control rather than silent corruption.

### `A7` — Isomorphic Dual Representation (Canonical Semantic Graph ↔ Regular Linear Surface)
- The single authoritative source representation of an YAANL program is a **Canonical Structured Semantic Graph / Node-ID-Addressed AST (Canonical IR)**—eliminating whitespace, indentation, and formatting ambiguity.
- YAANL simultaneously defines a strictly bijective (lossless, 1-to-1 reversible) **Regular Linear Surface Projection** tailored for LLM reading/writing and Context-Free Grammar (CFG) constrained decoding.
- **Rationale**: Guarantees `0` syntactic ambiguity for formal verifiers and diff/patch tools while enabling `100%` syntax-valid generation under constrained decoding.

### `A8` — Machine-Consumable Structured Verification Feedback
- Node addressing (`A2`, `A7`) and contract identifiers (`A1`) are co-designed so that compilers and formal verifiers emit minimal, structured diagnostic packets rather than human prose stack traces:
  `(Target Unit/Node ID, Violated Contract ID, Minimal Counterexample Input, Exact Local Dependency Slice)`.
- **Rationale**: Operationalizes high-efficiency in-model iterative programming and automated single-unit convergence.

### `A9` — Native Execution Path Recording, Exact Tensor/State Replay & Pluggable Inspection Tooling
- Multi-step reasoning states, floating-point matrix / KV-Cache execution paths, and structured intermediate states exchanged between sub-models are **first-class runtime-recorded execution traces**.
- **No Human-Readability Mandate**: Recorded tensor/matrix execution paths are NOT required to be human-readable. Their primary guarantee is **exact path-faithful replay** during debugging and auditing, operable directly by an **AI-Native Programmer**.
- **Pluggable Semantic Projections**: Optional human-readable or white-box semantic payload projections are supplied as **pluggable toolchain utilities**; the AI-Native programmer explicitly chooses whether to invoke them, which tool to use, and where.
- **Intervention & Cache Invalidation Invariant**:
  - Execution seams support pausing, auditing, and intervening in intermediate states (`TraceOnly`, `AuditHook`, `InterventionGate`).
  - Pass-through auditing (no state modification) reuses recorded KV-Cache / latent handles with zero recomputation.
  - Modifying an intermediate state during intervention deterministically invalidates stale tensor/KV-Cache handles, re-derives downstream forward state from the modified state, and records the intervention in the provenance trace (`T4`).

### `A10` — White-Box / Black-Box Stratification & Forward-Decode Goal-Satisfaction Equivalence
- YAANL explicitly distinguishes **synthesis/compilation non-uniqueness** from **deployed execution consistency**:
  - **Synthesis & Compilation Phase**: Owing to autoregressive forward-decoding dynamics and target-specific carrier assembly, compiling the same `Spec` may yield structurally different `Impl` realizations or compiled artifacts. **Multiple distinct realizations are equally valid so long as each satisfies the locked `Spec` and achieves the business goal at runtime.**
  - **Deployed Execution Phase**: Once a specific compiled artifact is accepted and locked under its Dual-Axis Version (`T2`), execution under an identical Target Environment Fingerprint remains `100%` consistent and reproducible.
- **Adjustable White-Box / Black-Box Granularity**:
  - *White-Box Layer*: Locked `Spec` contracts, deterministic control-flow skeleton, explicit memory containers, audit/intervention seams, and exception handlers.
  - *Black-Box Layer*: Bounded single-step/sub-model internal weights, forward-decode trajectories, and interchangeable goal-satisfying implementations.
  - Programmers tune the ratio of formal transparency vs. black-box execution efficiency by choosing where to place `Spec` boundaries and intermediate-state seams.

---

## 3. Resolution of Deferred Requirement `C5` (Language-Level Primitive Security)

**Decision**: **Minimalist Functional-Exception Primitive Model (No Heavy Mandatory Security Policy in Core)**.

- **What Enters Layer 1 (Language Core)**:
  - Following the `try-catch` / functional exception paradigm (`A6`), the Language Core retains **minimal functional exception primitives and hookable fault categories** (e.g., bound/budget breach, contract/trust check failure, hallucination assertion failure), along with optional explicit bound annotations usable in `Spec` verification (`A1`).
- **What Stays Outside Layer 1 (Delegated to Programmers & Layer 3/4 Toolchains)**:
  - The Language Core does **NOT** mandate intrusive universal taint-type annotations on every expression or hardcode business security policies into core syntax.
  - **How** to validate untrusted inputs, enforce execution bounds, catch/handle functional exceptions, or apply sandboxing is left flexibly to the **programmer / AI-native programmer** and composable **Layer 3 Engineering Suites (`E2`) / Layer 4 Interface Toolchains (`I1`)**.

---

## 4. Downstream Constraints for `RFC-0002`

`RFC-0002` (Core Formal Grammar, Type System & Canonical IR) MUST directly operationalize `A1`–`A10` and `C5` by specifying:
1. Exact Canonical IR node schema (with unique IDs) and its bijective Regular Linear Surface grammar (CFG-decodable, zero ambiguity).
2. Formal `Spec` / `Impl` dual-body grammar and dependency header format (`A1`, `A2`).
3. SSA dataflow representation, refinement type syntax, and domain/purity annotations (`A3`, `A4`, `A5`).
4. Explicit Stochastic Primitive syntax (Seeded Replay / Bounded Sampling), functional `assert` / `try-catch-finally` exception semantics, and `StateFrame` / intervention seam primitives (`A6`, `A9`, `C5`).
