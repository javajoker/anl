# ANL Prototype Workspace

> **Volatility Warning**: Every directory and artifact under `prototype/` is an **experimental engineering scaffold** created to support specification design, hypothesis testing, and iterative validation.
>
> **Any module in this workspace may be completely overturned, rewritten from scratch, restructured, or discarded** without backward-compatibility guarantees as the project advances through Design RFCs (`docs/rfcs/`).

See [Governance & Prototype Volatility Policy](../docs/en/00-governance-and-process.md#3-prototype-volatility--overturn-policy) for full lifecycle definitions.

---

## Module Status Registry

| Module Path | Architectural Layer | Current Status | Implementation Tech Stack | Scope / Notes |
| :--- | :--- | :--- | :--- | :--- |
| `prototype/core/` | Layer 1: ANL Language Core | `READY-FOR-PROTOTYPE` | Python *(initial throwaway prototype per RFC-0002)* | Formal grammar parser, bijective Canonical IR (`anl.ir/v1`), static type/domain/purity verifier, `anl.diag/v1` emitter |
| `prototype/compiler/` | Layer 2: Compiler & Runtime | `READY-FOR-PROTOTYPE` | Python / Rust target lowering *(per RFC-0003)* | Hybrid AOT lowering (`anl.ir/v1` → Rust/LLVM/WASM), orthogonal `Hit/Miss/Reject` carrier ABI, `anl.bundle/v1` Dual-Axis Manifest |
| `prototype/stdlib/` | Layer 3: Stdlib & Eng. Suite | `READY-FOR-PROTOTYPE` | Python / Rust *(per RFC-0004)* | Open 4-axis memory trait registry, foundational containers (`ExactStore`, `TraceLog`, `WorkingBuffer`, `SemanticMemory`, `LatentMemory`), `atomic` runtime, event bus & pluggable suites |
| `prototype/interface/` | Layer 4: Interface Toolchain | `READY-FOR-PROTOTYPE` | Python / MCP *(per RFC-0005)* | Cognitive alignment adapters, `anl.handoff/v1` gate, MCP/API/binary `ToolRef` bridges with record/replay stubs, human-in-the-loop `anl.debug_feedback/v1` loop |

---

## Rules for Prototype Contributions

1. **Specs Lead, Prototypes Validate**: Never silently change a frozen requirement (`docs/en/01-requirements-baseline-v1.0.md`) inside prototype code. Document findings and feed them back into Discussion → Review → Resolution.
2. **Explicit Status Header**: Every prototype module added here must declare its current status (`CONCEPT` / `PROTOTYPE` / `DRAFT-SPEC` / `BASELINE`) and the RFC or requirement IDs it targets.
3. **Zero Premature Lock-In**: Implementation languages, frameworks, and runtime dependencies are chosen only when a Design RFC explicitly justifies them—and remain replaceable until `BASELINE`.
