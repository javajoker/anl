# RFC-0006: Business Package Ecosystem (`.yaanlp`), Dual-Axis Registry & Structured Deterministic Concurrency

- **RFC ID**: `RFC-0006`
- **Status**: `ACCEPTED`
- **Version**: `1.0`
- **Authoritative Edition**: English (`docs/rfcs/RFC-0006-package-ecosystem-concurrency.md`)
- **Companion Chinese Edition**: [`docs/zh/rfcs/RFC-0006-package-ecosystem-concurrency.md`](../zh/rfcs/RFC-0006-package-ecosystem-concurrency.md)
- **Depends On**: [`RFC-0001`](./RFC-0001-ai-native-cognitive-paradigm.md), [`RFC-0002 (v1.2)`](./RFC-0002-core-grammar-type-system-ir.md), [`RFC-0003`](./RFC-0003-hybrid-aot-compiler-carriers.md), [`RFC-0004`](./RFC-0004-memory-contracts-trace-provenance.md), [`RFC-0005`](./RFC-0005-interface-toolchain-handoff.md)
- **Requirements Covered**: `E2` (Business Ecosystem & Governance Suites), `T1`/`T2`/`T3` (Dual-Axis Resolution & VRAM Carrier Lifecycle), `A2`/`A9` (Context-Window Protection & Deterministic Concurrent Replay)
- **Resolved Date**: `2026-11-29`

---

## 1. Tri-Modal Business Package Specification (`.yaanlp`)

YAANL business suites, third-party observability plugins (e.g., `jlog-yaanl`), Saga frameworks, custom memory containers (`RFC-0004`), and domain knowledge/adapter packs are distributed as **Tri-Modal `.yaanlp` Package Archives** (`yaanl.pkg/v1`):

```text
jlog-yaanl@1.2.0.yaanlp
├── yaanl.pkg.json      # Signed manifest: pkg_id, semver, unforgeable domain/tier export signatures,
│                     # model-matrix compatibility table, VRAM carrier load policies, event-bus hooks
├── stubs/            # Compact Spec-Only Interface Stubs (+ @ai-hint) for AI programmer context protection
├── ir/               # Canonical IR units (yaanl.ir/v1) for cross-package verification, inlining & T3 rewriting
├── native/           # Optional prebuilt native plugins (Default ABI: WASM Component Model / WIT; Opt-in: Rust/C FFI)
└── carriers/         # Optional prebuilt L2 KG snapshots or L3 LoRA/sub-matrix variants keyed by base_model_weight_hash
```

### Key Integrity & AI-Native Guarantees
1. **Unforgeable Domain & Purity Signatures**: Every exported unit/tool in `yaanl.pkg.json` carries a compiler-verified signature `(domain, tier, spec_hash)`. A `pure` Tier A unit importing an `effect` or `stochastic` package symbol fails static verification immediately (`E_DOMAIN_VIOLATION`), preventing hidden cost or hallucination leakage.
2. **Zero Context-Window Explosion**: When an AI-Native programmer writes code consuming external packages, tooling injects ONLY the minimal `stubs/` (`Spec` signatures + `@ai-hint`)—never loading full third-party `Impl` bodies into the model context window.
3. **Cross-Package Compilation Fusion**:
   - Package `ir/` units participate in whole-program SSA lowering (Rust/LLVM/WASM), cross-package dead-code elimination, and inlining (`RFC-0003`);
   - Package `native/` plugins bind via **WASM Component Model (WIT)** by default (portable, sandboxed), with explicit opt-in to Rust/C FFI for maximum low-level throughput;
   - Package `carriers/` bind directly into the project's `yaanl.bundle/v1` Dual-Axis Manifest;
   - Cross-cutting packages (such as `jlog-yaanl`) subscribe cleanly to Layer 2's Primitive Event Bus (`RFC-0004` Section 6) without invasive business-code coupling.

---

## 2. Dual-Axis Dependency Resolution & `yaanl.lock`

Project dependency resolution is locked in **`yaanl.lock` (`yaanl.lock/v1`)** across **two independent axes**:

1. **Logical Program Axis**: Locks every direct and transitive package's `(pkg_id, semver, spec_hash, logical_hash)`. Because YAANL unit identifiers embed exact versions (`"pkg/foo@1.2.0"`), **multiple versions of the same package coexist cleanly within one process**, eliminating diamond dependency conflicts.
2. **Target & Carrier Axis**: Locks both the resolved native ABI target (`wasm32` / `x86_64-native` / `aarch64-native`) and the exact carrier variant matching the project's `base_model_weight_hash`.

### Model-Matrix Mismatch Resolution Policy (Zero Silent Corruption)
If a package ships a prebuilt L3 LoRA/sub-matrix trained for `BaseModel A`, while the consuming project compiles against `BaseModel B`, the resolver enforces an explicit project-level policy:

| Policy | Behavior | Default |
| :--- | :--- | :--- |
| **`FAIL_BUILD`** | Halt compilation with structured compatibility diagnostic (`E_MODEL_MATRIX_MISMATCH`) | **Default (Safe)** |
| **`MATCH_EXACT`** | Fetch matching prebuilt variant for `BaseModel B` from registry if available | Auto-checked first |
| **`REBUILD_FROM_IR`** | If `.yaanlp` includes `ir/` + `Spec` + calibration set, invoke `T3` local recompilation/adaptation for `BaseModel B` | Explicit opt-in |
| **`FALLBACK_EXPLICIT`** | Explicitly downgrade package carrier to L2 KG or L4 Base Model, emitting compile warning and provenance record | Explicit opt-in |

---

## 3. Heavy Carrier Lifecycle & VRAM Lazy Mounting

While ordinary code lazy initialization is delegated to the lowered Rust/WASM host runtime (`OnceLock`, dynamic WASM instantiation), AI-Native packages may carry multi-hundred-MB LoRA sub-matrices, distilled sub-models, or large KG indexes.

`yaanl.pkg.json` and deployment configs declare explicit **Carrier Load Policies**:
- **`eager`**: Pre-mounted into VRAM/RAM at process startup (latency-critical hot paths).
- **`lazy`**: Mounted on first invocation of the `CarrierRef` and pinned in memory.
- **`on_demand_swap(vram_budget_mb, eviction: LRU | Priority)`**: Dynamically hot-swaps LoRA adapters / sub-models under a strict VRAM budget ceiling.

**Determinism Invariant**: Mounting, pinning, or evicting a carrier in VRAM may affect only cold-load latency; it MUST NEVER alter `target_fingerprint`, numerical results, or logical trace ordering under `D0`/`D1`.

---

## 4. Structured Deterministic Concurrency & Replayable Scheduling

### 4.1 Explicit Exclusion of Bare Locks from Language Core
Raw OS threads, bare `Mutex`/`RWLock`, and manual lock/unlock primitives are **excluded from YAANL Language Core** to prevent deadlocks, data races, and non-deterministic scheduling bugs by AI programmers. Low-level thread pools, coroutines, and lock primitives reside safely inside the lowered Rust/WASM host runtime and Layer 3 libraries.

### 4.2 Structured Fork-Join Parallelism (`par ... join`, `RFC-0002 v1.2`)
```yaanl
n_joined: JoinedOut = par {
  b1: ScoreA = call "risk.sub_a@1.0.0"(order);
  b2: ScoreB = call "risk.sub_b@1.0.0"(order);
} join (b1, b2) => record.JoinedOut { a: b1, b: b2 };
```

- **Shared-Nothing Immutable Inputs**: Parallel branches may read only immutable outer SSA bindings (zero data races by construction). The host runtime executes branches concurrently via threads, async coroutines, or batched GPU inference.
- **Deterministic Lexical Join Order**: Regardless of wall-clock completion order, `join` combines branch outputs and commits branch sub-traces strictly in **lexical declaration order (`b1`, then `b2`, ...)**.
- **Deterministic Cancellation & Unwinding**: If any branch raises an uncaught functional exception, sibling branches are deterministically cancelled and all `finally` / `atomic` rollback handlers execute cleanly.

### 4.3 Deterministic Replay of Concurrent Shared-Memory Access
- Whenever concurrent branches interact with shared `MemHandle` containers (`ExactStore`, `TraceLog`, `atomic(...)`), Layer 2 Runtime serializes operations through its monotonic **Logical Clock (`logical_seq`)** and records the exact total order into `yaanl.trace/v1`.
- During `yaanl replay`, concurrent branches replay strictly along the recorded `logical_seq` interleaving, preserving **`100%` deterministic replay (`T2`, `A9`)** even across concurrent multi-carrier or multi-agent workloads.
