# Governance, Engineering Process & Documentation Policy

> **Authoritative Source Notice**: The English documentation under `docs/en/` is the canonical, authoritative source of truth for the YAANL (Yet Another AI-Native Language) project. The Chinese documentation under `docs/zh/` is an aligned companion edition for broad semantic exploration and communication. In the event of any discrepancy or ambiguity between versions, the English specification prevails.

---

## 1. Purpose of This Process

Designing an AI-Native programming language involves spanning formal language theory, compiler engineering, machine learning systems, and software architecture. Natural-language discussions often achieve high-level semantic alignment while hiding critical ambiguities in terminology and system boundaries.

To prevent conceptual drift and premature engineering lock-in, all work in this repository strictly follows a **six-stage engineering lifecycle**.

---

## 2. Six-Stage Engineering Lifecycle

Every major milestone, subsystem, or RFC progresses sequentially through the following stages:

```text
[1. Discussion] --> [2. Review] --> [3. Resolution] --> [4. Design] --> [5. Execution] --> [6. Implementation]
       ^                  |                 |
       |____(iterate)_____|                 +--> Frozen Baseline / Approved RFC
```

1. **Discussion (讨论)**
   - Explore problem space, requirements, trade-offs, and first-principles hypotheses.
   - Broad semantic framing (including Chinese discussion) is encouraged to surface ideas without premature syntactic constraints.
2. **Review (评审)**
   - Conduct adversarial architectural and theoretical review.
   - Identify contradictions, hidden assumptions, impossible guarantees, unquantified claims, and missing system pillars.
3. **Resolution (决议)**
   - Resolve open contradictions and lock down exact qualitative definitions, quantitative acceptance criteria, system boundaries, and explicit Non-Goals.
   - Output: Frozen baseline documents or accepted RFCs under `docs/en/` (mirrored to `docs/zh/`).
4. **Design (设计)**
   - Derive formal specifications, language semantics, compiler intermediate representations (IR), interface contracts, and verification strategies strictly from approved Resolutions.
5. **Execution (执行)**
   - Break approved designs into phased engineering plans, validation benchmarks, and prototype milestones.
6. **Implementation (实现)**
   - Build, verify, and iterate on code artifacts and toolchains strictly against the approved specifications and acceptance criteria.

---

## 3. Prototype Volatility & Overturn Policy

To support documentation validation and iterative engineering exploration, this repository maintains a dedicated `prototype/` workspace alongside `docs/`.

Every module inside `prototype/` is governed by an explicit **Lifecycle Maturity Status**:

| Status Tag | Meaning | Stability Guarantee |
| :--- | :--- | :--- |
| `CONCEPT` | Directory/interface placeholder aligned with conceptual architecture | None; may be renamed, merged, or removed |
| `PROTOTYPE` | Experimental code built to validate specifications or hypotheses | **Explicitly unstable**; may be completely overturned, rewritten, or discarded as specs evolve |
| `DRAFT-SPEC` | Implementation tracking a draft Design RFC | Breaking changes expected without deprecation notice |
| `BASELINE` | Verified against a frozen Resolution & Design specification | Changes require formal RFC review and regression verification |

> **Core Rule**: Prototype implementations exist to **serve and stress-test specifications**, never to dictate or silently distort approved specifications. If a prototype exposes a flaw in a specification, the flaw must flow back through **Discussion → Review → Resolution**.

---

## 4. Document Structure & Change Rules

```text
docs/
├── en/                                       # Canonical / Authoritative English Docs
│   ├── 00-governance-and-process.md          # This document
│   ├── 01-requirements-baseline-v1.0.md      # Frozen Requirements Baseline v1.0
│   ├── 02-glossary-and-terminology.md        # Authoritative Bilingual Terminology
│   ├── 03-architecture-and-prototype-roadmap.md
│   ├── 04-scenarios-and-application-guide.md # End-to-End Scenarios & Implementation Reference
│   ├── 05-phase1-execution-plan.md           # Stage 5 Execution Plan (M1..M4)
│   └── 06-agent-harness-and-mcp-guide.md     # Agent Harness, Skills & MCP Guide
├── rfcs/                                     # Canonical English Design RFCs (RFC-0001..0006)
└── zh/                                       # Mirrored Chinese Companion Docs (synced with en/ & rfcs/)
    ├── 00-governance-and-process.md
    ├── 01-requirements-baseline-v1.0.md
    ├── 02-glossary-and-terminology.md
    ├── 03-architecture-and-prototype-roadmap.md
    ├── 04-scenarios-and-application-guide.md
    ├── 05-phase1-execution-plan.md
    ├── 06-agent-harness-and-mcp-guide.md
    └── rfcs/                                 # Mirrored Chinese Design RFCs
```

### Synchronization Rule
- Any normative change **must** be authored in `docs/en/` or `docs/rfcs/` first (or updated simultaneously with `docs/zh/` in the same commit).
- Every document carries a **Document Status**, **Version**, and **Last Resolved Date** in its header block.
- When a frozen baseline (e.g., `v1.0`) is revised, increment the version cleanly and record the change rationale in the document's Revision History.
