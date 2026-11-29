# YAANL — Yet Another AI-Native Language

> **Language / 语言**: **English (Authoritative)** | [简体中文](./README.zh.md)
>
> **Authoritative Source Notice**: English documentation (`README.md` and `docs/en/`) is the canonical specification of this project. Chinese documents are synchronized companions; in case of any ambiguity or conflict, the English version prevails.

---

## Overview

**YAANL (Yet Another AI-Native Language)** is a rigorous, unambiguous, formally verifiable programming language and multi-layer toolchain designed from first principles around **AI/LLM reasoning and inference characteristics** rather than human working-memory conventions.

YAANL establishes a strict architectural boundary between:
- **Deterministic, formally verifiable computation** compiled to efficient, low-energy traditional machine code;
- **Explicitly declared probabilistic neural inference** (conceptually analogous to `Math.random()`) governed by deterministic assertion/exception semantics (`assert` / `Exception`), reproducible target environment fingerprints, and pluggable cost-optimized knowledge/workflow carriers (hardcoded logic, KG/RAG, fine-tuned sub-matrices, or distilled sub-models);
- **Explicit memory container abstractions** (analogous to `Set` / `Map` / `List`) with formal fidelity and capability boundaries;
- **Decoupled external interface toolchains** handling multi-modal cognitive alignment (human natural language, legacy code, binaries, APIs, MCP) outside the Language Core.

---

## Current Project Stage

```text
[x] 1. Discussion  -->  [x] 2. Review  -->  [x] 3. Resolution (Requirements v1.0)
                                                    |
                                                    v
[x] 4. Design (RFC-0001..0006 ALL ACCEPTED)  -->  [x] 5. Execution Plan  -->  [x] 6. Phase 1 Prototype (M1–M4 DONE)
```

- **Frozen Baseline**: [Requirements Baseline Resolution v1.0](./docs/en/01-requirements-baseline-v1.0.md)
- **Accepted Design RFCs (`RFC-0001`–`RFC-0006` — Stage 4 Complete)**:
  - [`RFC-0001` — AI-Native Cognitive Paradigm & Core Language Characteristics](./docs/rfcs/RFC-0001-ai-native-cognitive-paradigm.md)
  - [`RFC-0002` (`v1.2`) — Core Formal Grammar, Type System & Canonical IR](./docs/rfcs/RFC-0002-core-grammar-type-system-ir.md)
  - [`RFC-0003` — Hybrid AOT Compiler, Orthogonal Carrier Primitives & Deterministic Lowering](./docs/rfcs/RFC-0003-hybrid-aot-compiler-carriers.md)
  - [`RFC-0004` — Open Memory Container Contracts, Atomic Composition, Trace Replay & Provenance](./docs/rfcs/RFC-0004-memory-contracts-trace-provenance.md)
  - [`RFC-0005` — Multi-Modal Interface Toolchain, Handoff Gate & Human/AI Closed-Loop Workflows](./docs/rfcs/RFC-0005-interface-toolchain-handoff.md)
  - [`RFC-0006` — Business Package Ecosystem (`.yaanlp`), Dual-Axis Registry & Structured Concurrency](./docs/rfcs/RFC-0006-package-ecosystem-concurrency.md)
- **Scenarios & Execution Reference**: [Scenarios & Application Reference Guide](./docs/en/04-scenarios-and-application-guide.md) (self-contained entry guide for Stage 5/6)

---

## Four-Layer Architecture

```text
X-Modal Inputs (Natural Language / Legacy Code / Binaries / MCP / APIs)
      |
      v
[Layer 4] External Interface Toolchain  (Cognitive Alignment + Protocol Adapters)
      |  --- Engineering Handoff Gate (100% Syntactically & Statically Valid YAANL) ---
      v
[Layer 1] YAANL Language Core             (Formal Kernel + Stochastic/Exception Primitives + Spec/Impl Split)
      |
      +---> [Layer 2] Hybrid AOT Compiler & Deterministic Runtime
      |      (Machine Code + Pluggable Carriers + Overlay Precedence + Dual-Axis Versioning + Rewriting)
      |
      +---> [Layer 3] Standard Library & Engineering Suite
             (Explicit Memory Containers + Retries/Saga + Sandbox + Budgets + Audit)
```

---

## Documentation Index

| Document | English (Canonical) | Chinese (Companion) | Status |
| :--- | :--- | :--- | :--- |
| Governance & Engineering Process | [`docs/en/00-governance-and-process.md`](./docs/en/00-governance-and-process.md) | [`docs/zh/00-governance-and-process.md`](./docs/zh/00-governance-and-process.md) | `BASELINE` |
| Requirements Baseline Resolution v1.0 | [`docs/en/01-requirements-baseline-v1.0.md`](./docs/en/01-requirements-baseline-v1.0.md) | [`docs/zh/01-requirements-baseline-v1.0.md`](./docs/zh/01-requirements-baseline-v1.0.md) | `RESOLVED / BASELINE` |
| Bilingual Precision Glossary (`v1.1`) | [`docs/en/02-glossary-and-terminology.md`](./docs/en/02-glossary-and-terminology.md) | [`docs/zh/02-glossary-and-terminology.md`](./docs/zh/02-glossary-and-terminology.md) | `BASELINE` |
| Conceptual Architecture & Roadmap (`v1.1`) | [`docs/en/03-architecture-and-prototype-roadmap.md`](./docs/en/03-architecture-and-prototype-roadmap.md) | [`docs/zh/03-architecture-and-prototype-roadmap.md`](./docs/zh/03-architecture-and-prototype-roadmap.md) | `BASELINE` |
| Scenarios & Application Reference Guide | [`docs/en/04-scenarios-and-application-guide.md`](./docs/en/04-scenarios-and-application-guide.md) | [`docs/zh/04-scenarios-and-application-guide.md`](./docs/zh/04-scenarios-and-application-guide.md) | `REFERENCE` |
| Phase 1 Execution Plan (`M1`–`M4`) | [`docs/en/05-phase1-execution-plan.md`](./docs/en/05-phase1-execution-plan.md) | [`docs/zh/05-phase1-execution-plan.md`](./docs/zh/05-phase1-execution-plan.md) | `ACTIVE` |
| Agent Harness, Skills & MCP Guide | [`docs/en/06-agent-harness-and-mcp-guide.md`](./docs/en/06-agent-harness-and-mcp-guide.md) | [`docs/zh/06-agent-harness-and-mcp-guide.md`](./docs/zh/06-agent-harness-and-mcp-guide.md) | `ACTIVE` |
| `RFC-0001`: AI-Native Paradigm & Characteristics | [`docs/rfcs/RFC-0001-ai-native-cognitive-paradigm.md`](./docs/rfcs/RFC-0001-ai-native-cognitive-paradigm.md) | [`docs/zh/rfcs/RFC-0001-ai-native-cognitive-paradigm.md`](./docs/zh/rfcs/RFC-0001-ai-native-cognitive-paradigm.md) | `ACCEPTED` |
| `RFC-0002` (`v1.2`): Core Grammar, Types & Canonical IR | [`docs/rfcs/RFC-0002-core-grammar-type-system-ir.md`](./docs/rfcs/RFC-0002-core-grammar-type-system-ir.md) | [`docs/zh/rfcs/RFC-0002-core-grammar-type-system-ir.md`](./docs/zh/rfcs/RFC-0002-core-grammar-type-system-ir.md) | `ACCEPTED` |
| `RFC-0003`: Hybrid AOT Compiler & Carrier Primitives | [`docs/rfcs/RFC-0003-hybrid-aot-compiler-carriers.md`](./docs/rfcs/RFC-0003-hybrid-aot-compiler-carriers.md) | [`docs/zh/rfcs/RFC-0003-hybrid-aot-compiler-carriers.md`](./docs/zh/rfcs/RFC-0003-hybrid-aot-compiler-carriers.md) | `ACCEPTED` |
| `RFC-0004`: Open Memory Contracts, Atomics & Trace Replay | [`docs/rfcs/RFC-0004-memory-contracts-trace-provenance.md`](./docs/rfcs/RFC-0004-memory-contracts-trace-provenance.md) | [`docs/zh/rfcs/RFC-0004-memory-contracts-trace-provenance.md`](./docs/zh/rfcs/RFC-0004-memory-contracts-trace-provenance.md) | `ACCEPTED` |
| `RFC-0005`: Interface Toolchain, Handoff & Closed-Loop Debug | [`docs/rfcs/RFC-0005-interface-toolchain-handoff.md`](./docs/rfcs/RFC-0005-interface-toolchain-handoff.md) | [`docs/zh/rfcs/RFC-0005-interface-toolchain-handoff.md`](./docs/zh/rfcs/RFC-0005-interface-toolchain-handoff.md) | `ACCEPTED` |
| `RFC-0006`: `.yaanlp` Package Ecosystem & Structured Concurrency | [`docs/rfcs/RFC-0006-package-ecosystem-concurrency.md`](./docs/rfcs/RFC-0006-package-ecosystem-concurrency.md) | [`docs/zh/rfcs/RFC-0006-package-ecosystem-concurrency.md`](./docs/zh/rfcs/RFC-0006-package-ecosystem-concurrency.md) | `ACCEPTED` |
| Design RFCs Index | [`docs/rfcs/README.md`](./docs/rfcs/README.md) | — | `COMPLETE` |

---

## Repository Layout & Prototype Notice

```text
.
├── README.md              # Project overview (Authoritative English)
├── README.zh.md           # Project overview (Mirrored Chinese)
├── docs/
│   ├── en/                # Canonical English specifications, scenarios & guides
│   ├── zh/                # Synchronized Chinese companion docs
│   └── rfcs/              # Design & technical RFCs (RFC-0001..0006 ACCEPTED)
├── mcp/                   # Standard stdio MCP server launcher & client config
├── skills/                # Portable LLM skills (skills/yaanl-engineer/SKILL.md)
├── agents/                # Multi-agent AI-Native Engineer role specs
├── harness/               # Universal LLM harness, StdioMCPClient & closed-loop team tests
└── prototype/             # Experimental 4-layer prototype (UNSTABLE / SUBJECT TO REWRITE)
    ├── README.md          # Module maturity registry & volatility rules
    ├── core/              # Layer 1 prototype (M1)
    ├── compiler/          # Layer 2 prototype (M2)
    ├── stdlib/            # Layer 3 prototype (M3)
    └── interface/         # Layer 4 prototype + MCP server (M4)
```

> **Prototype Volatility Notice**: The `prototype/` workspace exists to validate specifications and iterate on engineering hypotheses. Every module inside `prototype/` is **explicitly experimental** and may be completely overturned, rewritten, or discarded as Design RFCs progress. See [`prototype/README.md`](./prototype/README.md) for current module status.
