# RFC-0004: Open Memory Container Contracts, Atomic Composition, Trace Replay & Provenance

- **RFC ID**: `RFC-0004`
- **Status**: `ACCEPTED`
- **Version**: `1.0`
- **Authoritative Edition**: English (`docs/rfcs/RFC-0004-memory-contracts-trace-provenance.md`)
- **Companion Chinese Edition**: [`docs/zh/rfcs/RFC-0004-memory-contracts-trace-provenance.md`](../zh/rfcs/RFC-0004-memory-contracts-trace-provenance.md)
- **Depends On**: [`RFC-0001`](./RFC-0001-ai-native-cognitive-paradigm.md), [`RFC-0002 (v1.2)`](./RFC-0002-core-grammar-type-system-ir.md), [`RFC-0003`](./RFC-0003-hybrid-aot-compiler-carriers.md)
- **Requirements Covered**: `E1`, `T4`, `A9`, plus `E2` runtime hooks & future-proof memory extensibility
- **Resolved Date**: `2026-11-29`

---

## 1. Open Four-Axis Memory Trait Model (`E1` — Future-Proofing for Evolving AI)

Hardcoding a closed enum of memory types into the core language grammar would break whenever new AI memory paradigms emerge (e.g., persistent KV-Cache banks, test-time-training fast weights, temporal decaying episodic stores, or CRDT multi-agent blackboards).

Instead, Layer 1 (`RFC-0002 v1.1+`) defines an **open `MemHandle<Trait, T>` contract** governed by **four orthogonal mathematical capability axes**. Every standard or third-party (`.yaanlp`) memory container MUST declare its machine-readable **Memory Capability Profile**:

| Capability Axis | Allowed Descriptor Values | Static / Runtime Guarantee |
| :--- | :--- | :--- |
| **1. Fidelity Axis** | `Lossless` \| `BoundedLossy(metric, bound)` \| `LatentOpaque(target_fp)` | Distinguishes bit-exact symbolic state (`100%`), bounded approximate retrieval (e.g., Recall@K), and fingerprint-bound continuous tensor/KV/fast-weight states (`D0` replayable) |
| **2. Representation Axis** | `Symbolic` \| `IndexGraph` \| `TensorParametric` | Declares physical data representation without coupling language grammar to storage engines |
| **3. Mutability / History Axis** | `AppendOnly` \| `VersionedMVCC` \| `BoundedEvicting(cap)` \| `TemporalDecaying(policy)` | Declares mutation lifecycle, capacity eviction behavior, or temporal decay semantics |
| **4. Atomicity & Ordering Axis** | `AtomicRollback` \| `Compensable` \| `CRDTConvergent` | Governs whether the container supports native staged commit/rollback inside `atomic(...)` blocks or requires explicit compensation / CRDT convergence |

> **Extensibility Guarantee**: Any future AI memory architecture can be packaged as a `.yaanlp` library (`RFC-0006`) by declaring its four-axis Capability Profile—requiring **zero breaking changes to the YAANL Language Core grammar** while retaining full static checking of fidelity mixing, capacity bounds, and atomicity.

---

## 2. Standard Library Foundational Memory Containers (`E1`)

Layer 3 Standard Library ships **4 foundational implementations + 1 reserved neural-latent specification slot**, explicitly selected by AI programmers according to business requirements (conceptually analogous to `Set` / `Map` / `List`):

| Container | Capability Profile (4 Axes) | Qualitative Contract & Quantitative Boundary |
| :--- | :--- | :--- |
| **`ExactStore<K, V>`** | `Lossless` · `Symbolic` · `VersionedMVCC` · `AtomicRollback` | Bit-exact (`100%`) key-value state with MVCC snapshots and logical-clock serialization; missing keys return `Option<V>` (zero `null`) |
| **`TraceLog<T>`** | `Lossless` · `Symbolic` · `AppendOnly` · `AtomicRollback` *(staged)* | Bit-exact (`100%`) append-only immutable log; every entry binds `(logical_seq, unit_id, node_id)` for deterministic replay & audit |
| **`WorkingBuffer<T>`** | `Lossless` · `Symbolic` · `BoundedEvicting(cap)` · `AtomicRollback` | Explicit bounded context buffer anchored to target model effective context limit `cap <= L_eff(M)`; MUST declare explicit overflow policy (`RaiseBoundExceeded` or explicit `EvictPolicy`). **Silent lossy summarization is forbidden.** |
| **`SemanticMemory<Q, V>`** *(incl. `GraphMemory`)* | `BoundedLossy(Recall@K, >= r)` · `IndexGraph` · `VersionedMVCC` · `Compensable` | Explicit approximate semantic/graph retrieval returning `Seq<ScoredHit<V>>` with scores & provenance refs; MUST publish `recall_at_k_bound`, `embedding_model_hash`, and `index_hash` |
| **`LatentMemory<T>`** *(Reserved Slot)* | `LatentOpaque(target_fp)` · `TensorParametric` · `VersionedMVCC` · `AtomicRollback` | Reserved standard trait for persistent KV-Cache banks, recurrent hidden states, and fast-weight parametric memory; requires `D0` determinism for exact replay |

---

## 3. Mixed-Container Atomic Composition Primitive (`atomic`)

When an AI programmer mixes multiple containers inside a single business step (e.g., updating `ExactStore`, appending to `TraceLog`, updating `WorkingBuffer`, and writing to `SemanticMemory`), a mid-step exception (`BoundExceeded`, `HallucinationDrift`, `CarrierFailure`) would otherwise cause **Torn State** and break deterministic replay.

### 3.1 Language Meta-Primitive Semantics (`RFC-0002 v1.1+`)
```yaanl
n_res: OutType = atomic(m_exact, m_buf, m_trace) {
  ... // Mixed container operations executed under a single logical transaction
  return val;
} on_abort (e) {
  ... // Statically required ONLY if any handle declares Atomicity = Compensable
};
```

### 3.2 Static Two-Tier Atomicity Enforcement (Zero False Guarantees)
1. **Native Transactional Containers (`Atomicity = AtomicRollback`)**:
   - Runtime executes staged writes inside the `atomic` scope.
   - Normal exit commits all listed containers together under a single monotonic **`logical_seq`** (preventing concurrent interleaving of half-written states).
   - Any uncaught exception deterministically rolls back `100%` of staged mutations across all `AtomicRollback` containers.
2. **External / Non-Rollbackable Containers (`Atomicity = Compensable`, e.g., external vector DBs)**:
   - The static verifier inspects every handle listed in `atomic(...)`.
   - If any handle has `Atomicity = Compensable`, the compiler **statically requires** an explicit `on_abort (e) { ... }` compensation block (or requires moving the operation out of `atomic` into a Layer 3 Saga workflow). This statically eliminates the classic distributed-systems bug of assuming an external store rolled back when it physically could not.

---

## 4. Native Execution Path Recording, Exact Replay & Branching Intervention (`A9`, `T4`)

### 4.1 Execution Trace Schema (`yaanl.trace/v1`)
Designed natively for **AI-Native programmers and automated debugging toolchains**—with **zero requirement for human readability on the hot path**:

```json
{
  "trace_version": "yaanl.trace/v1",
  "trace_id": "tr_01J...",
  "parent_branch": null,
  "branch_point_seq": null,
  "bundle_fingerprint": "sha256:<target-and-program-dual-axis-fp>",
  "determinism_grade": "D0",
  "events": [
    {
      "logical_seq": 42,
      "unit_id": "risk.assess_order@1.0.0",
      "node_id": "n4",
      "kind": "INFER | SEAM | MEM_OP | ATOMIC_COMMIT | ATOMIC_ABORT | EXCEPTION | INTERVENTION",
      "input_hash": "sha256:...",
      "output_hash": "sha256:...",
      "tensor_path_ref": "cas://tensors/<sha256>",
      "kv_cache_ref": "cas://kv/<sha256>",
      "carrier_prov": { "layer": "L3_SUBMATRIX", "hash": "sha256:..." }
    }
  ]
}
```

### 4.2 Exact Path Replay, Forking Intervention & Pluggable Projection
- **Exact Replay (`yaanl replay --trace <id> --stop-at <seam_id>`)**:
  - Under `D0` determinism, strictly replays floating-point matrix and KV-Cache execution paths frame-by-frame along recorded `logical_seq` ordering (including deterministically serialized concurrent events).
- **Immutable Fork-on-Intervention**:
  - Pass-through auditing at a `seam` reuses existing `kv_cache_ref` with zero recomputation.
  - Modifying intermediate state at a `seam` deterministically invalidates stale downstream `kv_cache_ref`, **forks a new immutable trace branch** (`parent_branch = tr_01J...`, `branch_point_seq = 42`), and records the `INTERVENTION` event so original and patched runs can be diffed cleanly.
- **Optional Pluggable Semantic Projection**:
  - Human-readable views are produced strictly on demand via `tool.project(frame, projector)` chosen by the AI programmer; zero mandatory projection overhead is imposed on execution.

---

## 5. End-to-End Provenance & Four-Way Fault Attribution (`T4`)

Every emitted value and committed state change carries provenance metadata (`yaanl.prov/v1`) forming a traceable lineage DAG capable of attributing any runtime anomaly to exactly one of four root-cause domains:

| Attribution Domain | Root-Cause Anchor |
| :--- | :--- |
| `INTERFACE_ALIGNMENT` | Layer 4 Interface Toolchain alignment input & handoff artifact hash |
| `DETERMINISTIC_LOGIC` | Exact `unit_id`, `node_id`, `logical_hash`, and input values |
| `CARRIER_FIDELITY` | Exact carrier layer (`L1`/`L2`/`L3`), carrier version hash, and `Hit`/`Miss`/`Reject` trace |
| `STOCHASTIC_RUNTIME` | `target_fingerprint`, `seed` / sampling config, `determinism_grade`, and `tensor_path_ref` |

---

## 6. Runtime Primitive Event Bus (Supporting Pluggable Business Suites like `jlog`)

To keep Layer 2 minimal while enabling rich business observability ecosystems (`RFC-0003` Section 5.2):
- Layer 2 Runtime emits a strictly ordered, zero-business-logic **Primitive Event Stream** (`unit_enter`, `unit_exit`, `seam_hit`, `infer_done`, `atomic_commit`, `atomic_abort`, `exception_raised`, `mem_op`).
- Business observability suites—such as a `jlog-yaanl` leveled logger, compliance archiver, latency/energy profiler, or human-audit notifier—are developed as standard **`.yaanlp` business packages** (`RFC-0006`) subscribing to this event bus.
- AI programmers attach, configure severity/sampling levels, and hot-swap these packages without modifying Language Core code.
