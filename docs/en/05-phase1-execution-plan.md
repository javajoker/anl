# Phase 1 Execution Plan (Vertical Slice Prototype)

- **Document Status**: `ACCEPTED / STAGE 5 EXECUTION PLAN`
- **Version**: `1.0`
- **Authoritative Edition**: English (`docs/en/05-phase1-execution-plan.md`)
- **Companion Chinese Edition**: [`docs/zh/05-phase1-execution-plan.md`](../zh/05-phase1-execution-plan.md)
- **Normative Anchors**: [Requirements Baseline v1.0](./01-requirements-baseline-v1.0.md), [`RFC-0001`–`RFC-0006`](../rfcs/README.md), [Scenarios & Application Guide](./04-scenarios-and-application-guide.md)

> **Prototype Volatility Notice**: All code produced under `prototype/` during Phase 1 carries status `PROTOTYPE` per [Governance & Prototype Volatility Policy](./00-governance-and-process.md#3-prototype-volatility--overturn-policy). Any module may be completely overturned, rewritten, or discarded as empirical lessons feed back into specifications.

---

## 1. Local Toolchain & Zero-Friction Baseline

- **Primary Prototype Host**: Python `3.12+` standard library + `pytest` (zero mandatory external Python dependencies; optional Z3 SMT adapter slot).
- **Native Lowering Target**: Local `rustc` / `cargo` toolchain to verify real Tier A degeneration from `yaanl.ir/v1` to standalone native machine code with zero AI runtime dependencies.

---

## 2. Four Sequential Milestones (`M1` → `M4`)

Each milestone is independently testable, verified via `pytest`, and committed cleanly before starting the next milestone.

### Milestone `M1`: `prototype/core/` — `RFC-0002 v1.2` Frontend, Bijective Canonical IR & Static Verifier
- **Deliverables**:
  - `lexer.py` & `parser.py`: Unambiguous LL(1) recursive-descent parser covering `RFC-0002 v1.2` (`unit`, `domain`, `tier`, `deps` [`unit`/`pkg`/`carrier`/`mem`/`tool`], `types` [`record`/`sum`], `spec` [`in`/`out`/`pre`/`post`/`raises`], pre-impl `@ai-hint`, `impl` atomic SSA + `match`/`loop`/`try-catch-finally`/`atomic`/`par ... join`/`infer`/`seam`/`mem.*`, post-unit `@doc`).
  - `ir.py` & `printer.py`: Bijective `.yaanl ↔ yaanl.ir/v1` serializer & pretty-printer + deterministic SHA-256 `logical_hash` (**strictly excluding `@ai-hint` and `@doc`**).
  - `checker.py` & `diagnostics.py`: SSA single-assignment & dominance check, strong static type check (zero implicit coercion / zero implicit `null`), Domain Lattice (`pure < effect < stochastic`) & Tier A/B/C static purity rules, open `MemTrait` `atomic(...)` `on_abort` check for `Compensable` handles, built-in decidable `Spec` contract checker (with pluggable SMT/Z3 hook), and `yaanl.diag/v1` JSON diagnostic emitter.
  - `cli.py`: `parse | format | hash | verify` CLI commands.
- **Quantitative Acceptance Criteria**:
  - Golden Scenario 1 (`pricing.calc_discount@1.0.0`) & Scenario 2 (`risk.assess_order@1.0.0`) parse and pass static verification (`100%`).
  - Bijective round-trip `parse(print(ir)) == ir` = `100%`.
  - Editing `@ai-hint` or `@doc` leaves `logical_hash` `100%` unchanged.
  - Negative tests (SSA redefinition, Tier A domain violation, `Compensable` `atomic` missing `on_abort`, unproven `post` contract) emit valid `yaanl.diag/v1` with exact `culprit_nodes` (`100%` pass in `pytest`).

### Milestone `M2`: `prototype/compiler/` — Tier A Native Lowering to Rust (`rustc`) & Orthogonal Carrier ABI
- **Deliverables**:
  - `rust_lowering.py`: Lowers verified `tier A` (`domain pure`) `yaanl.ir/v1` into idiomatic, warning-free Rust source + CLI runner harness.
  - `bundler.py`: Compiles lowered Rust via `rustc` into a standalone native binary and emits a `yaanl.bundle/v1` Dual-Axis Manifest (`base_model_weight_hash: null` for Tier A).
  - `carrier_abi.py`: Reference Layer 2 tri-state `CarrierResult (Hit | Miss | Reject)` ABI + Layer 3 `OverlayChain` (`L1 > L2 > L3 > L4`) deterministic short-circuit verification.
- **Quantitative Acceptance Criteria**:
  - Scenario 1 compiles end-to-end `.yaanl → yaanl.ir/v1 → .rs → native binary` and executes test vectors natively with `0` AI runtime dependency.
  - `OverlayChain` verifies `100%` deterministic short-circuiting of L1/L2 `Hit` and `Reject` over L3/L4.

### Milestone `M3`: `prototype/stdlib/` — Open 4-Axis Memory Containers, `atomic` Rollback, Trace Replay & Event Bus
- **Deliverables**:
  - `memory.py`: Open 4-Axis Memory Capability Trait Registry + `ExactStore`, `TraceLog`, `WorkingBuffer` (enforcing $L_{\text{eff}}$ cap with `BoundExceeded`), and mock `SemanticMemory` (`Compensable`).
  - `atomic_runtime.py`: Monotonic `logical_seq` staged-commit & `100%` exception rollback engine for `atomic(...) [on_abort (...)]`.
  - `trace_replay.py` & `event_bus.py`: `yaanl.trace/v1` recorder, `D0` path replay + immutable Fork-on-Intervention (stale downstream `kv_cache_ref` invalidation), plus Primitive Event Bus with a sample `jlog-yaanl` subscriber.
- **Quantitative Acceptance Criteria**:
  - Scenario 4 `atomic` abort rolls back all `AtomicRollback` containers `100%` cleanly and triggers `on_abort` on `SemanticMemory`.
  - Scenario 5 `seam` intervention forks an immutable child trace branch while invalidating stale downstream cache refs; `jlog-yaanl` dynamically switches verbosity with zero core code edits.

### Milestone `M4`: `prototype/interface/` — Handoff Gate, Record-and-Replay `ToolRef` Stub & Human/AI Loop
- **Deliverables**:
  - `handoff_gate.py`: `yaanl.handoff/v1` validator gating artifacts into `prototype/core/` with mandatory `alignment_provenance`.
  - `io_stub.py`: Mandatory Record-and-Replay `ToolRef` outbound stub (replays recorded responses by default with zero repeated external side effects).
  - `debug_loop.py`: `yaanl.debug_feedback/v1` dual-path demo (Path A ephemeral override / Path B Spec evolution) + `ESCALATE_TO_ALIGNMENT` oscillation circuit breaker on an unsatisfiable `Spec`.
- **Quantitative Acceptance Criteria**:
  - Malformed handoffs rejected `100%` at `handoff_gate`; `replay` executes `0` live external calls by default; unsatisfiable specs trigger `ESCALATE_TO_ALIGNMENT` cleanly within $K$ steps.
