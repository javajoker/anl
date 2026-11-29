---
name: yaanl-engineer
description: Author, verify, debug, compile, and evolve YAANL (Yet Another AI-Native Language) units using the YAANL MCP Toolchain Control Plane (`yaanl_parse`, `yaanl_format`, `yaanl_verify`, `yaanl_handoff_validate`, `yaanl_build`, `yaanl_run_native`, `yaanl_self_drive_step`, `yaanl_intervene_trace`). Use whenever writing `.yaanl` code, migrating requirements into formal `Spec` contracts, fixing `yaanl.diag/v1` counterexamples, or compiling Tier A native binaries.
---

# YAANL AI-Native Engineer Skill

Use this skill to operate as an **AI-Native Engineer** targeting the **YAANL (Yet Another AI-Native Language)** 4-layer architecture (`RFC-0001`–`RFC-0006`).

## 1. Core Authoring Rules (First-Principles YAANL)

Read [references/ebnf-cheatsheet.md](./references/ebnf-cheatsheet.md) (or fetch MCP resource `yaanl://docs/ebnf-cheatsheet`) before generating `.yaanl` code. Always obey:

1. **Spec-First (`A1`)**: Always author `spec { in ...; out ...; pre ...; post ...; raises ...; }` **before** `impl { ... }`. Never weaken a locked `Spec` unless explicitly operating in Layer 4A Cognitive Alignment.
2. **Atomic Single-Operation SSA (`A3`, `RFC-0002 v1.2`)**: Inside `impl`, every binding MUST be a single atomic operation (`n1: Float64 = mul(amount, 0.9);`) with a unique `NODE_ID` (`n1`, `n2`, ...) defined before use. Never nest arithmetic expressions inside `impl` statements.
3. **Zero Implicit Behavior (`A4`)**: Never mix `Int64` and `Float64` in `add`/`sub`/`mul`/`div`. Never use implicit `null`; use `Option<T>` and exhaustive `match`.
4. **Static Purity & Domains (`A5`)**:
   - `domain pure tier A`: Zero `mem.*`, zero `infer.*`, zero `carrier`, zero `effect`/`stochastic` calls. Compiles via `yaanl_build` to standalone native machine code with zero AI runtime.
   - `domain effect tier B`: Allows explicit `mem.*`, `atomic(...)`, `tool.project`, and `effect` packages (e.g., `yaanl.std/jlog@1.2.0::emit`).
   - `domain stochastic tier B|C`: Allows explicit `infer.seeded` / `infer.sample`, `seam`, and `frame.value`.
5. **Mixed-Container Atomicity (`RFC-0004`)**: Whenever `atomic(...)` includes a `Compensable` container (such as `SemanticMemory` or `GraphMemory`), you MUST provide an explicit `on_abort (e) { ... }` block.
6. **Structured Concurrency (`RFC-0006`)**: In `par { b1: ...; b2: ...; } join (b1, b2) => ...`, `join` variable order MUST match lexical branch declaration order.
7. **Asymmetric Dual Comments (`RFC-0002` Section 4)**:
   - Place optional AI guidance in `@ai-hint { ... }` **before `impl`** (causal forward-decode guidance).
   - Place optional human documentation in `@doc "..."` **after `impl`** (prevents prefix attention contamination and preserves KV-Cache prefixes).
   - Both are zero-semantics metadata excluded from `logical_hash`.

## 2. Standard Closed-Loop Engineering Workflow (via MCP)

1. **Cognitive Alignment & Handoff**:
   - If user requirements contain unresolved ambiguities, list them in `unresolved_holes` and call `yaanl_handoff_validate` → receive `NEEDS_ALIGNMENT` and ask/resolve before compiling.
   - Once complete, call `yaanl_handoff_validate` with `raw_source_snapshot` to cross the `yaanl.handoff/v1` gate and attach `INTERFACE_ALIGNMENT` provenance.
2. **Verify & Surgical Micro-Iteration**:
   - Call `yaanl_self_drive_step(session_id, source)` (or `yaanl_verify`).
   - On `FAILED` / `CONTINUE`, inspect the returned `yaanl.diag/v1` packet (`error_code`, `contract_id`, `culprit_nodes`, `minimal_dep_slice`, `counterexample`) and patch **only** the culprit SSA nodes.
   - If the tool returns `ESCALATE_TO_ALIGNMENT` (`E_SPEC_UNSAT` or `logical_hash` oscillation), **STOP patching `impl` immediately** and escalate back to Cognitive Alignment to resolve the contradictory `Spec`.
3. **Format & Hash Verification**:
   - Call `yaanl_format` to confirm bijective Canonical IR round-trip and record `(spec_hash, logical_hash)`.
4. **Native Build & Execution (Tier A)**:
   - Call `yaanl_build(source, build_mode="release")` to lower to Rust and compile via `rustc` into a standalone native binary + `yaanl.bundle/v1`.
   - Call `yaanl_run_native(binary_path, args)` on positive, boundary, and negative contract test vectors.
5. **Debug & Human Intervention (`RFC-0004`, `RFC-0005`)**:
   - Use `yaanl_intervene_trace(trace, seam_id, patched_value)` for `D0` pass-through audit (`patched_value=null` → reuses KV-Cache) or Path A ephemeral override (forks immutable child trace + invalidates stale downstream KV-Cache).
   - For permanent business rule changes (Path B), bump unit version, pass through `yaanl_handoff_validate` with `origin_trace_ref`, rebuild via `yaanl_build`, and verify regression vectors.
