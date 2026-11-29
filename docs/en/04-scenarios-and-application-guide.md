# YAANL Scenarios & Application Reference Guide

- **Document Status**: `REFERENCE GUIDE (NON-NORMATIVE)`
- **Version**: `1.0`
- **Authoritative Edition**: English (`docs/en/04-scenarios-and-application-guide.md`)
- **Companion Chinese Edition**: [`docs/zh/04-scenarios-and-application-guide.md`](../zh/04-scenarios-and-application-guide.md)

> **Purpose**: This guide lives outside `docs/rfcs/` and synthesizes concrete end-to-end engineering scenarios, worked YAANL examples, and operational workflows derived from the design discussions behind `RFC-0001`–`RFC-0006`. It serves as a self-contained operational reference for **Stage 5 (Execution Planning)** and **Stage 6 (Prototype Implementation)** without requiring access to prior chat transcripts.

---

## 1. Mental Model & Layered Ecosystem Analogy

When planning implementations or onboarding engineers/AI programmers, map the four YAANL layers to a familiar software engineering stack:

| YAANL Layer | Familiar Analogy | What Lives Here | Who Controls Evolution |
| :--- | :--- | :--- | :--- |
| **Layer 1: Language Core** | Java Language Specification | Minimal formal grammar, SSA dataflow, refinement types, `infer`, `seam`, `try/catch/finally`, `atomic`, `par ... join`, `@ai-hint`/`@doc` | Core Spec (`RFC-0001`, `RFC-0002 v1.2`) |
| **Layer 2: Compiler & Runtime** | `javac` + `JVM` | Static verifier, Rust/LLVM/WASM lowering, `Hit/Miss/Reject` carrier ABI, `D0/D1/D2` determinism primitives, `yaanl.bundle/v1`, `yaanl.trace/v1`, Event Bus | Compiler/Runtime (`RFC-0003`, `RFC-0004`) |
| **Layer 3: Stdlib & Business Suites** | `JDK` + `Spring Boot` + `jlog` + `Maven/Cargo` | Open-trait Memory Containers (`ExactStore`, `WorkingBuffer`, `TraceLog`, `SemanticMemory`, `LatentMemory`), carrier combinators (`OverlayChain`, `VerifyCascade`, `ConsensusVote`), Saga, sandbox, `.yaanlp` packages | AI Programmers & Ecosystem Packages (`RFC-0004`, `RFC-0006`) |
| **Layer 4: Interface Toolchain** | API Gateway + Product Alignment | Natural-language Cognitive Alignment (may use frontier LLMs), MCP/REST/Binary `ToolRef` bridges, Record/Replay I/O stubs, Human Debug Feedback workflows | Independent Interface Toolchains (`RFC-0005`) |

---

## 2. Eight Canonical End-to-End Application Scenarios

### Scenario 1: Pure Symbolic Tier A Rule Engine (Zero-AI Degeneration)
- **Use Case**: Deterministic pricing, tax calculation, compliance rule validation, or cryptographic routing where zero probabilistic inference is required.
- **How It Works**:
  - Written as `domain pure tier A` with SMT-decidable `Spec` pre/post-conditions and immutable SSA `Impl`.
  - Pass 1 formally proves `post` contracts via SMT.
  - Pass 2 lowers directly to **Rust → Native Machine Code / WASM32** (`RFC-0003`).
- **Outcome**: Standalone binary with **zero AI runtime dependency**, zero inference latency/energy cost, and `100%` mathematical verification.
- **Prototype Anchor**: Primary vertical slice target for `prototype/core/` + `prototype/compiler/` MVP.

```yaanl
unit "pricing.calc_discount@1.0.0"
domain pure tier A

spec {
  in  amount : Float64 where (amount > 0.0);
  in  is_vip : Bool;
  out final  : Float64 where (final > 0.0 && final <= amount);
  post c_post_vip : (is_vip == true => final <= amount * 0.9);
}

@ai-hint {
  lowering_note: "pure arithmetic tier A; eligible for direct Rust/WASM native codegen";
}

impl {
  n1: Float64 = mul(amount, 0.9);
  n2: Float64 = match (is_vip) {
    true  => n1;
    false => amount;
  };
  return n2;
}

@doc "Computes final order price with a deterministic 10% VIP discount; provably positive and bounded by input amount."
```

---

### Scenario 2: Hybrid Major/Minor Enterprise Risk Engine (Multi-Carrier Assembly)
- **Use Case**: High-volume order risk assessment needing ultra-low inference energy in production while supporting rapid same-day policy hotfixes.
- **How It Works**:
  - **Major Release (`v1.0.0`, `yaanl build --mode release`)**: Distills domain knowledge and temporal workflow patterns into a compact **L3 LoRA sub-matrix / distilled sub-model** paired with compiled deterministic machine code.
  - **Minor Hotfix (`v1.0.1`, `yaanl build --mode hotfix`)**: Reuses the frozen L3 weights without re-training; deploys an **L1 Hardcoded rule patch** or **L2 KG rule overlay** in seconds.
  - **Runtime Execution**: AI programmer composes Layer 3 `OverlayChain` (`L1 > L2 > L3 > L4` via `Hit/Miss/Reject`) and optionally wraps L3 in a `VerifyCascade` that escalates gray-zone confidence scores to an L4 base model.
  - **Exception Handling**: Any confidence/range breach raises `HallucinationDrift`, deterministically caught by `try / catch / finally` to fail safe (`Action.Hold`) and write an audit entry.

```yaanl
unit "risk.assess_order@1.0.0"
domain stochastic tier B

deps {
  unit "risk.rule_score@1.0.0" : pure (Order) -> Score;
  pkg  "yaanl.std/jlog@1.2.0::emit" : effect (AuditEntry) -> Unit;
  carrier "risk.model_v2"      : CarrierRef<OrderFeat, RiskOut>;
  mem "audit_trace"            : MemHandle<TraceLog, AuditEntry>;
}

types {
  record Order        { id: Text, amount: Float64, currency: Text };
  record Score        { value: Float64 };
  record OrderFeat    { order: Order, base: Score };
  sum    Action       [ Approve | Hold | ManualReview ];
  record RiskOut      { score: Float64, suggested_action: Action };
  record RiskDecision { score: Float64, action: Action };
  record AuditEntry   { id: Text };
}

spec {
  in  order : Order where (order.amount > 0.0);
  in  seed  : Int64;
  out res   : RiskDecision where (res.score >= 0.0 && res.score <= 1.0);

  pre  c_pre_1  : (order.currency != "");
  post c_post_1 : (res.score >= 0.8 => res.action == Action.Hold);
  raises [ HallucinationDrift, CarrierFailure, BoundExceeded ];
}

@ai-hint {
  carrier_strategy: "major release via L3 LoRA sub-matrix; hotfix rules via L1/L2 overlay";
  verify_cascade:   "route L3 scores in [0.65, 0.80] to L4 base verifier in Layer 3 suite";
}

impl {
  n1: Score     = call "risk.rule_score@1.0.0"(order);
  n2: OrderFeat = record.OrderFeat { order: order, base: n1 };

  n3: RiskDecision = try {
    n4: StateFrame<RiskOut> = infer.seeded(
      carrier: "risk.model_v2",
      input:   n2,
      seed:    seed
    );
    n5: StateFrame<RiskOut> = seam "s_review_1"(n4, mode: AuditHook);
    n6: RiskOut             = frame.value(n5);
    n7: Float64             = field(n6, score);

    assert c_hal_1 : (n7 >= 0.0 && n7 <= 1.0)
      else raise HallucinationDrift("score_out_of_range");

    n8: Bool   = ge(n7, 0.8);
    n9: Action = field(n6, suggested_action);
    n10: Action = match (n8) {
      true  => Action.Hold;
      false => n9;
    };
    n11: RiskDecision = record.RiskDecision { score: n7, action: n10 };
    return n11;
  } catch (e: HallucinationDrift | CarrierFailure) {
    n12: RiskDecision = record.RiskDecision { score: 1.0, action: Action.Hold };
    return n12;
  } finally {
    n13: Text       = field(order, id);
    n14: AuditEntry = record.AuditEntry { id: n13 };
    n15: Unit       = mem.append("audit_trace", n14);
    n16: Unit       = call "yaanl.std/jlog@1.2.0::emit"(n14);
  };

  return n3;
}

@doc "Assesses order risk combining deterministic rule scoring with a seeded neural carrier; fails safe to Hold on hallucination drift and appends an immutable audit record."
```

---

### Scenario 3: AI-Native Programmer Micro-Iteration & Self-Driving Loop
- **Use Case**: An AI-Native programmer autonomously writes, verifies, patches, and compiles a new unit driven via Layer 4B's MCP/JSON-RPC Toolchain Control Plane (`RFC-0005`).
- **How It Works**:
  1. Receives a locked `Spec` (+ optional `@ai-hint`) across the `yaanl.handoff/v1` gate.
  2. Reads only compact `stubs/` (`Spec-Only`) for external `.yaanlp` packages—zero context bloat (`RFC-0006`).
  3. Generates `Impl` under CFG-constrained decoding (`100%` syntax-valid).
  4. Runs `yaanl verify`: if `c_post_1` fails SMT proof, receives a minimal `yaanl.diag/v1` packet (`culprit_nodes: ["n10"]`, minimal counterexample) and surgically patches only `n10`.
  5. **Circuit Breaker**: If `Spec` itself is unsatisfiable (`E_SPEC_UNSAT`) or `K` patches oscillate without converging, the Control Plane halts and emits `ESCALATE_TO_ALIGNMENT` back to Sub-Layer 4A.

---

### Scenario 4: Mixed-Container Memory & Atomic Transaction Safety
- **Use Case**: A workflow must simultaneously update exact account state (`ExactStore`), append a compliance event (`TraceLog`), push context into `WorkingBuffer` (bounded by $L_{\text{eff}}(M)$), and index a summary into an external vector store (`SemanticMemory`).
- **How It Works**:
  - AI programmer wraps the operations in `atomic("acct_store", "work_buf", "audit_log", "vec_mem") { ... } on_abort (e) { ... }` (`RFC-0002 v1.2`, `RFC-0004`).
  - Static verifier sees `vec_mem` has `Atomicity = Compensable`, so it **statically enforces** the presence of `on_abort (e)` (preventing torn external writes).
  - If `work_buf` hits $L_{\text{eff}}(M)$ and throws `BoundExceeded`, the runtime atomically rolls back `acct_store`, `work_buf`, and `audit_log` under a single logical clock transaction and executes `on_abort (e)` to compensate `vec_mem`.
  - **Future Compatibility**: When next-gen persistent KV-Cache or fast-weight `LatentMemory` arrives, it plugs in as a `.yaanlp` package declaring its 4-axis capability profile (`LatentOpaque` · `TensorParametric` · `VersionedMVCC` · `AtomicRollback`) with zero grammar changes.

---

### Scenario 5: Multi-Step Tensor-Path Debugging & Human Multi-Modal Intervention
- **Use Case**: A multi-step sub-model pipeline produces an unexpected decision in production; both AI-Native debuggers and human business stakeholders need to inspect, patch, and evolve the system.
- **How It Works**:
  1. **AI-Native Exact Path Replay**: An AI debugger invokes `yaanl replay --trace tr_01 --stop-at s_step_2` under `D0` determinism. The runtime replays exact floating-point matrix and KV-Cache paths (`tensor_path_ref`, `kv_cache_ref`)—without forcing human prose conversion—and serves all external MCP/API responses from recorded I/O stubs (`RFC-0005`).
  2. **Optional Human Inspection**: When a human stakeholder wants to audit `s_step_2`, the AI debugger explicitly invokes an optional pluggable projector `tool.project(frame, "human.markdown_v1")`.
  3. **Human Multi-Modal Intervention** (e.g., human replies in natural language + attaches an updated policy table):
     - **Path A (Ephemeral Override)**: Sub-Layer 4A converts the instruction into a typed state patch validated by `yaanl.handoff/v1`; injecting it at `s_step_2` invalidates stale downstream KV-Cache, forks a new immutable trace branch (`parent_branch = tr_01`), and finishes this run cleanly.
     - **Path B (Permanent Evolution)**: Toolchain wraps `yaanl.debug_feedback/v1` and routes back to Sub-Layer 4A Cognitive Alignment → updates `Spec` & regression test → AI programmer iterates `Impl` → `hotfix`/`release` rebuild → verifies fix by replaying against `tr_01`.

---

### Scenario 6: Business Package Ecosystem (`jlog-yaanl`), VRAM Lazy Mount & Parallel Consensus
- **Use Case**: A production system consumes a third-party leveled logging package (`jlog-yaanl`), two domain LoRA carrier packs (`fraud-pack`, `credit-pack`), and runs both carriers in parallel for low-latency consensus.
- **How It Works**:
  - `yaanl.lock` locks both Program Axis hashes and Target Axis (`base_model_weight_hash` + `wasm32`/`native`) variants (`RFC-0006`).
  - `jlog-yaanl` subscribes to Layer 2's Primitive Event Bus (`RFC-0004`); the AI programmer configures business logging severity dynamically without touching Language Core code.
  - Because `fraud-pack` and `credit-pack` carry large LoRA matrices, deployment sets `on_demand_swap(vram_budget_mb: 4096, eviction: LRU)`—swapping adapters under VRAM caps with zero impact on `D0`/`D1` logical outputs.
  - Parallel inference uses `par { b1: ...; b2: ...; } join (b1, b2) => ...`: branches run concurrently on the host runtime (Rust/WASM async/batched GPU), while `join` merges outputs and trace logs strictly in lexical order (`b1`, then `b2`) with `logical_seq` serialization for `100%` replayability.

---

### Scenario 7: Cross-Generation Base Model or Inference Framework Upgrade
- **Use Case**: The organization upgrades its open-weight base model from `OpenModel-v2` to `OpenModel-v3` (or switches inference engine from `llama.cpp` to a new `vLLM` kernel).
- **How It Works**:
  - **Fast Path (`yaanl recompile`)**: Keeps `Spec` and `Impl` untouched; re-lowers and re-assembles carriers, issuing a new Target Axis fingerprint in `yaanl.bundle/v1`. If a third-party `.yaanlp` package lacks a matching `OpenModel-v3` LoRA variant, `FAIL_BUILD` halts safely unless `REBUILD_FROM_IR` or `FALLBACK_EXPLICIT` is enabled (`RFC-0006`).
  - **Optimization Path (`yaanl rewrite`)**: Locks `spec_hash` (`100%` bit-identical), synthesizes a simplified `Impl'` leveraging `OpenModel-v3`'s stronger reasoning depth (`A10`), proves `100%` static/SMT compliance, runs regression equivalence ($\ge \tau_{\text{equiv}}$), and hands the candidate bundle + Verification Certificate to the AI Project Manager's internal control toolchain (`RFC-0003`) for canary rollout or sign-off.

---

### Scenario 8: Legacy Software & MCP Ecosystem Integration
- **Use Case**: Integrating YAANL into an enterprise running legacy Java/C++ binaries, REST services, and existing MCP tool servers.
- **How It Works**:
  - **Immediate Interop (Black-Box Wrapping)**: Auto-generate typed `ToolRef<In, Out>` stubs from OpenAPI/Protobuf/MCP schemas or WIT wrappers; wrap outbound calls with mandatory Record-and-Replay I/O stubs (`RFC-0005`). Expose compiled `.yaanlb` units outbound as MCP Tools or Rust/C FFI libraries.
  - **Gradual Modernization (Strangler Rewrite)**: Sub-Layer 4A extracts formal `Spec` contracts and behavioral test suites from legacy source modules, feeding them across `yaanl.handoff/v1` so AI-Native programmers incrementally replace legacy modules with verified YAANL units.

---

## 3. Execution Planning & Prototype Implementation Checklist

When entering **Stage 5 (Execution)** and **Stage 6 (Implementation)** in a fresh session, use this document alongside the authoritative specs in the following order:

1. **Governance & Process**: [`00-governance-and-process.md`](./00-governance-and-process.md)
2. **Requirements & Acceptance Criteria**: [`01-requirements-baseline-v1.0.md`](./01-requirements-baseline-v1.0.md)
3. **Exact Terminology**: [`02-glossary-and-terminology.md`](./02-glossary-and-terminology.md)
4. **Architecture & Phased Roadmap**: [`03-architecture-and-prototype-roadmap.md`](./03-architecture-and-prototype-roadmap.md)
5. **Normative Design RFCs**: [`RFC-0001`](../rfcs/RFC-0001-ai-native-cognitive-paradigm.md) → [`RFC-0002 (v1.2)`](../rfcs/RFC-0002-core-grammar-type-system-ir.md) → [`RFC-0003`](../rfcs/RFC-0003-hybrid-aot-compiler-carriers.md) → [`RFC-0004`](../rfcs/RFC-0004-memory-contracts-trace-provenance.md) → [`RFC-0005`](../rfcs/RFC-0005-interface-toolchain-handoff.md) → [`RFC-0006`](../rfcs/RFC-0006-package-ecosystem-concurrency.md)
6. **Recommended First End-to-End Prototype Vertical Slice**:
   - **`prototype/core/` (Python)**: Implement `RFC-0002 v1.2` Lexer/Parser, bijective `.yaanl ↔ yaanl.ir/v1` round-tripper, metadata-excluding `logical_hash`, static SSA/Type/Domain/Tier checker, and `yaanl.diag/v1` emitter tested against **Scenario 1** and **Scenario 2** above.
   - **`prototype/compiler/` (Python → Rust)**: Lower **Scenario 1** (Tier A pure unit) from `yaanl.ir/v1` to standalone Rust source, compile via `rustc`, and verify zero-AI native execution + `yaanl.bundle/v1` Dual-Axis Manifest generation.
   - **`prototype/stdlib/`**: Implement in-memory `ExactStore`, `WorkingBuffer` (enforcing $L_{\text{eff}}$ overflow), `TraceLog`, `atomic(...)` staged rollback, and `yaanl.trace/v1` + Event Bus hooks tested against **Scenario 4** and **Scenario 5**.
   - **`prototype/interface/`**: Implement `yaanl.handoff/v1` validator + Record-and-Replay `ToolRef` stub tested against **Scenario 8**.
