# RFC-0003: Hybrid AOT Compiler, Orthogonal Carrier Primitives & Deterministic Lowering

- **RFC ID**: `RFC-0003`
- **Status**: `ACCEPTED`
- **Version**: `1.0`
- **Authoritative Edition**: English (`docs/rfcs/RFC-0003-hybrid-aot-compiler-carriers.md`)
- **Companion Chinese Edition**: [`docs/zh/rfcs/RFC-0003-hybrid-aot-compiler-carriers.md`](../zh/rfcs/RFC-0003-hybrid-aot-compiler-carriers.md)
- **Depends On**: [`RFC-0001`](./RFC-0001-ai-native-cognitive-paradigm.md), [`RFC-0002`](./RFC-0002-core-grammar-type-system-ir.md), [Requirements Baseline v1.0](../en/01-requirements-baseline-v1.0.md)
- **Requirements Covered**: `T1`, `T2`, `T3`, plus compiler-layer enforcement of `C4`, `A9`, `A10`
- **Resolved Date**: `2026-11-29`

---

## 1. Architectural Principle: Minimal Meta-Primitives Over Hardcoded Topologies

Following the layered separation established in [Requirements Baseline v1.0](../en/01-requirements-baseline-v1.0.md) (`Language Core / Compiler-Runtime / Standard Library & Business Suite / Interface Toolchain`), Layer 2 (Compiler & Runtime) MUST NOT hardcode opinionated business topologies, logging levels, or release-approval workflows.

Instead, Layer 2 provides **minimal, orthogonal, formally verifiable compilation and runtime primitives**:
- **Layer 2 (Compiler & Runtime)** owns: static purity splitting, deterministic lowering via mature native toolchains, individual carrier build/ABI contracts, hardware determinism primitives, Dual-Axis Manifest locking, and neutral recompilation/rewriting tooling.
- **Layer 3 (Standard Library & Business Suite)** + **AI Programmers / AI Project Managers** own: composing multi-carrier topologies (`Overlay`, `VerifyCascade`, `ConsensusVote`, `ShadowCompare`, etc.), benchmarking and debugging candidate schemes before release, configuring pluggable business observability/audit levels (analogous to `jlog`/`slf4j`), and governing rollout/approval controls.

---

## 2. End-to-End Hybrid AOT Compilation Pipeline

```text
yaanl.ir/v1 (Canonical IR + Spec + @ai-hint)
   │
   ├── [Pass 1: Static Verification & Purity Splitting]
   │     - Executes RFC-0002 checks (SSA, types, refinements, domain lattice, SMT Spec)
   │     - Partitions dependency graph into Tier A (pure), Tier B (closed carrier), Tier C (open model)
   │
   ├── [Pass 2: Deterministic Lowering via Mature Compiled Ecosystems]
   │     - Lowers Pure SSA, algebraic types, exhaustive match, deterministic cleanup,
   │       and carrier invocation glue to Rust / LLVM IR / WASM
   │     - Pure Tier A programs terminate here --> standalone native/WASM binary, ZERO AI runtime
   │
   ├── [Pass 3: Pluggable Physical Carrier Build & Binding]
   │     - Builds/binds each declared CarrierRef<In, Out> to its configured physical backend:
   │       (L1 Hardcode | L2 KG/RAG | L3 Fine-Tuned Sub-Matrix / Distilled Sub-Model | L4 Base Model)
   │     - Build Modes: dev (fast proxy) | hotfix (reuse frozen L3, rebuild L1/L2) | release (full build)
   │
   ├── [Pass 4: Fidelity & Specification Verification Gate]
   │     - Evaluates assembled artifact against locked Spec contracts and verification benchmarks
   │     - Emits machine-readable Verification Certificate
   │
   └── [Pass 5: Dual-Axis Packaging (.yaanlb Artifact Bundle)]
         - Locks Program Axis (unit_id, spec_hash, logical_hash)
         - Locks Target & Carrier Axis (Target Environment Fingerprint + carrier hashes)
```

---

## 3. Deterministic Lowering Strategy: Reusing Mature Compiled Toolchains (`T1`)

Rather than building a low-level optimizer, register allocator, and multi-architecture code generator from scratch, YAANL's deterministic lowering backend targets **existing battle-tested compiled language ecosystems**:

- **Primary Native Lowering Path**: `yaanl.ir/v1` (Deterministic SSA) → **Rust** (or directly **LLVM IR**) → **Native Machine Code (x86_64 / ARM64)** & **WASM32**.
- **Structural Alignment Advantages**:
  - YAANL immutable SSA bindings (`n1: T = ...`) map 1-to-1 to immutable Rust `let` bindings.
  - YAANL closed `record`, tagged `sum`, `Option<T>`, and exhaustive `match` map 1-to-1 to Rust `struct`, `enum`, `Option<T>`, and compiler-checked exhaustive `match`.
  - YAANL deterministic cleanup (`finally`) maps cleanly to scoped RAII (`Drop`) guards.
  - Inherits decades of LLVM optimization, low-energy native execution, memory safety, cross-compilation, and native FFI without reinventing compiler infrastructure.
- **Tier A Degeneration Guarantee**: Any YAANL program or module statically classified as `tier A` (`domain pure`, zero `carrier` dependencies) compiles through this path into a standalone traditional machine-code or WASM binary with **zero AI runtime dependencies**.

---

## 4. Orthogonal Carrier ABI & Composable Multi-Carrier Topologies (`T1`)

### 4.1 Atomic Single-Carrier ABI (Layer 2 Primitive)
Every compiled or attached physical carrier—regardless of whether it is hardcoded machine logic, a KG/RAG index, a LoRA/adapter sub-matrix, a distilled sub-model, or a base model—exposes one **uniform, strongly typed Tri-State Resolution ABI**:

```text
CarrierResult<Out> = Sum [
  | Hit(value: Out, confidence: Float64, frame: StateFrame<Out>, provenance: CarrierProv)
  | Miss(reason: Text, provenance: CarrierProv)
  | Reject(code: Text, detail: Text, provenance: CarrierProv)
]
```

- **`Hit`**: Definitive resolution produced by this carrier.
- **`Miss`**: Input lies outside this carrier's explicit domain/patch scope; caller may fall through or route elsewhere.
- **`Reject`**: Explicit hard block/negative rule; immediately halts fallback and raises a functional exception (`CarrierFailure` / `ContractViolation`) if uncaught.

### 4.2 Deterministic Overlay Precedence Primitive (Layer 2 Guarantee)
When multiple carriers are layered as explicit version overrides (e.g., Major release distilled weights + Minor release KG/hardcoded hotfix), Layer 2 provides a deterministic short-circuit precedence rule:

```text
L1 Explicit Hardcoded Logic  >  L2 External KG / Rule Overlay  >  L3 Sub-Matrix / Distilled Sub-Model  >  L4 Base Model
```

Any `Hit` or `Reject` from a higher-priority layer deterministically short-circuits lower layers, preventing stale implicit weights from overriding explicit hotfixes.

### 4.3 Composable Business Topologies (Layer 3 Libraries & AI Programmer Choice)
Because real-world AI workloads vary widely, multi-carrier topologies are **composed by AI programmers using YAANL primitives and Layer 3 libraries**—NOT hardcoded as a closed list in the compiler:
- **Overlay Chain (`OverlayChain`)**: L1 → L2 → L3 → L4 short-circuiting via `Hit`/`Miss`/`Reject`.
- **Verify Cascade (`VerifyCascade`)**: Fast L3 distilled sub-model primary execution + conditional L4 base-model or symbolic verifier cross-check on low confidence or audit sampling.
- **Parallel Consensus (`ConsensusVote`)**: Multi-carrier execution with deterministic aggregation/quorum assertions.
- **Shadow / Canary (`ShadowCompare`)**: Run candidate L3/L4 carrier asynchronously alongside production L1/L3 and record divergence metrics.
- **Debug-to-Release Workflow**: The AI programmer prototypes, benchmarks latency/energy/fidelity across candidate compositions in `dev` / staging, and commits the validated composition as the production `release` configuration.

---

## 5. Dual-Axis Bundle, Hardware Determinism Primitives & Pluggable Business Grading (`T2`, `A9`)

### 5.1 Dual-Axis Bundle Manifest (`yaanl.bundle/v1`)
```json
{
  "bundle_version": "yaanl.bundle/v1",
  "build_mode": "dev | hotfix | release",
  "program_axis": {
    "unit_id": "risk.assess_order@1.0.0",
    "spec_hash": "sha256:<immutable-spec-hash>",
    "logical_hash": "sha256:<canonical-ir-hash-excluding-metadata>"
  },
  "target_axis": {
    "target_fingerprint": "sha256:<combined-target-fp>",
    "native_target": "x86_64-native | aarch64-native | wasm32",
    "base_model_weight_hash": "sha256:<weights-or-none>",
    "inference_engine": {
      "name": "vllm | llama.cpp | native",
      "version": "...",
      "core_determinism_grade": "D0 | D1 | D2",
      "kernel_flags": ["deterministic_reduction", "fixed_batch_invariance"]
    },
    "carriers": [
      { "ref": "risk.rule_patch", "layer": "L1_HARDCODE", "hash": "sha256:..." },
      { "ref": "risk.kg_hotfix", "layer": "L2_KG_OVERLAY", "version": "1.0.3", "hash": "sha256:..." },
      { "ref": "risk.model_v2", "layer": "L3_SUBMATRIX", "version": "1.0.0", "hash": "sha256:..." }
    ]
  },
  "verification_certificate": {
    "spec_smt_verified": true,
    "fidelity_score": 0.992,
    "fidelity_threshold": 0.98
  }
}
```

### 5.2 Core Runtime Determinism Primitives vs. Business Tooling Levels
YAANL strictly separates **raw runtime capability grades** (Layer 2) from **business observability/logging grades** (Layer 3):

1. **Core Runtime Determinism Grades (Layer 2 Primitives — selected per unit/deployment by the AI Programmer)**:
   - **`D0` (Bit-Exact Tensor Replay)**: Deterministic reduction kernels + batch-invariant scheduling + fixed seed; guarantees bit-identical floating-point matrix and KV-Cache replay (required when enabling `A9` exact tensor-path debugging).
   - **`D1` (Output-Consistent)**: Same seed and greedy decoding guarantee identical structured/token outputs while allowing higher-throughput hardware kernels.
   - **`D2` (Bounded Stochastic)**: Used explicitly for `infer.sample(...)` exploratory/sampling steps.
2. **Business Observability, Logging & Audit Grades (Layer 3 Pluggable Tooling — analogous to `jlog` / `slf4j`)**:
   - Built atop YAANL's `seam`, `StateFrame`, and trace-event meta-primitives (`A9`, `T4`).
   - AI programmers plug in and configure business-level logging verbosity, sampling audit rates, optional semantic projection tools, and compliance alerts independently of the compiler core.

---

## 6. Build Modes, Cross-Generation Recompilation & Neutral Rewriting Tooling (`T3`, `C4`, `A10`)

### 6.1 Three Cost-Balanced Build Modes
- **`dev`**: Zero heavy distillation; binds local hardcode/KG and base-model proxy for fast AI-Native coding loops.
- **`hotfix`**: Reuses frozen Major Release L3 distilled sub-model / sub-matrix weights; incrementally recompiles only updated L1 Hardcode or L2 KG overlay patches in seconds.
- **`release`**: Full compilation including major-version distillation/sub-matrix training (where configured), fidelity gating, and Dual-Axis Bundle certification.

### 6.2 Neutral Recompilation & Semantics-Preserving Rewriting Tooling
When open-weight models or LLM inference frameworks upgrade, Layer 2 exposes two **neutral CLI/API toolchain operations**:
1. **`yaanl recompile`**: Keeps `Spec` and `Impl` unchanged; re-lowers and re-assembles carriers for the new Target Environment Fingerprint.
2. **`yaanl rewrite`**: Locks `spec_hash` (`C4`) and synthesizes a new candidate `Impl'` targeting the new model capability profile (`A10`), strictly verifying:
   - `spec_hash` bit-identity = `100%`;
   - `RFC-0002` static type, domain, purity, and SMT checks = `100%` pass;
   - Behavioral regression equivalence suite $\ge \tau_{\text{equiv}}$.

### 6.3 Externalized Engineering Governance (Internal Control)
`yaanl recompile` and `yaanl rewrite` emit self-contained candidate bundles, structural diffs, verification certificates, and regression reports. **Release control, approval policies, canary promotion, and rollback workflows are NOT hardcoded in the compiler**; they are orchestrated by external engineering governance toolchains operated by the **AI Programmer or AI Project Manager**.
