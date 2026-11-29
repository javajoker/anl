# YAANL Prototype Workspace

> **Volatility Warning**: Every directory and artifact under `prototype/` is an **experimental engineering scaffold** created to support specification design, hypothesis testing, and iterative validation.
>
> **Any module in this workspace may be completely overturned, rewritten from scratch, restructured, or discarded** without backward-compatibility guarantees as the project advances through Design RFCs (`docs/rfcs/`).

See [Governance & Prototype Volatility Policy](../docs/en/00-governance-and-process.md#3-prototype-volatility--overturn-policy) for full lifecycle definitions.

---

## Module Status Registry

| Module Path | Architectural Layer | Current Status | Implementation Tech Stack | Scope & Normative Anchors |
| :--- | :--- | :--- | :--- | :--- |
| `prototype/core/` | Layer 1: YAANL Language Core | `PROTOTYPE` *(M1 Complete)* | Python 3.12 stdlib *(throwaway prototype per RFC-0002 v1.2)* | Formal LL(1) parser, bijective Canonical IR (`yaanl.ir/v1`), metadata-excluding `logical_hash`, static SSA/type/domain/purity/`atomic` verifier, built-in bounded prover, `yaanl.diag/v1` emitter & CLI (`pytest prototype/core/tests/`) |
| `prototype/compiler/` | Layer 2: Compiler & Runtime | `PROTOTYPE` *(M2 Complete)* | Python → Rust/LLVM (`rustc`) *(per RFC-0003, RFC-0006)* | Hybrid AOT lowering (`yaanl.ir/v1` → Rust → standalone native binary + `par ... join` via `std::thread::scope`), `yaanl.bundle/v1` Dual-Axis Manifest, orthogonal `Hit/Miss/Reject` ABI, `OverlayChain` & `VerifyCascade` (`pytest prototype/compiler/tests/`) |
| `prototype/stdlib/` | Layer 3: Stdlib & Eng. Suite | `PROTOTYPE` *(M3 Complete)* | Python 3.12 stdlib *(per RFC-0004, RFC-0006)* | Open 4-axis memory trait registry, foundational containers (`ExactStore`, `TraceLog`, `WorkingBuffer` w/ $L_{\text{eff}}$, `SemanticMemory`), `atomic` logical-clock rollback runtime, `yaanl.trace/v1` D0 replay & Fork-on-Intervention, Event Bus & `jlog-yaanl` (`pytest prototype/stdlib/tests/`) |
| `prototype/interface/` | Layer 4: Interface Toolchain | `READY-FOR-PROTOTYPE` | Python / MCP *(per RFC-0005)* | Cognitive alignment adapters, `yaanl.handoff/v1` gate, MCP/API/binary `ToolRef` bridges with record/replay stubs, MCP Control Plane & human-in-the-loop `yaanl.debug_feedback/v1` loop (`RFC-0005`) |

> **Self-Contained Starting Guide**: See [`docs/en/04-scenarios-and-application-guide.md`](../docs/en/04-scenarios-and-application-guide.md) (Golden Scenarios 1–8 & Recommended First Vertical Slice) and [`docs/en/03-architecture-and-prototype-roadmap.md`](../docs/en/03-architecture-and-prototype-roadmap.md) before writing prototype code.

---

## Rules for Prototype Contributions

1. **Specs Lead, Prototypes Validate**: Never silently change a frozen requirement (`docs/en/01-requirements-baseline-v1.0.md`) inside prototype code. Document findings and feed them back into Discussion → Review → Resolution.
2. **Explicit Status Header**: Every prototype module added here must declare its current status (`CONCEPT` / `PROTOTYPE` / `DRAFT-SPEC` / `BASELINE`) and the RFC or requirement IDs it targets.
3. **Zero Premature Lock-In**: Implementation languages, frameworks, and runtime dependencies are chosen only when a Design RFC explicitly justifies them—and remain replaceable until `BASELINE`.
