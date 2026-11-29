# Agent Harness, Skills & MCP Integration Guide

- **Document Status**: `REFERENCE GUIDE / ACTIVE PROTOTYPE`
- **Version**: `1.0`
- **Authoritative Edition**: English (`docs/en/06-agent-harness-and-mcp-guide.md`)
- **Companion Chinese Edition**: [`docs/zh/06-agent-harness-and-mcp-guide.md`](../zh/06-agent-harness-and-mcp-guide.md)
- **Normative Anchors**: [`RFC-0005`](../rfcs/RFC-0005-interface-toolchain-handoff.md) (Toolchain Control Plane & Human/AI Closed Loop), [`05-phase1-execution-plan.md`](./05-phase1-execution-plan.md)

> **Goal**: Enable **any LLM or agentic IDE** (Antigravity, Claude Code, Codex, Cursor, Gemini CLI, or custom OpenAI-compatible/local models) to immediately discover, connect to, and drive the full YAANL 4-layer prototype as an individual AI-Native Engineer or a coordinated multi-agent engineering team.

---

## 1. Repository Enablement Assets

| Asset Directory | Purpose | Portability |
| :--- | :--- | :--- |
| [`mcp/`](../../mcp/mcp_config.json) | Standard JSON-RPC 2.0 / MCP `2024-11-05` stdio server launcher (`run_mcp_server.sh`) & client config (`mcp_config.json`) | Any MCP-compatible client / IDE |
| [`skills/yaanl-engineer/`](../../skills/yaanl-engineer/SKILL.md) | Portable `SKILL.md` + `RFC-0002 v1.2` EBNF cheatsheet teaching any LLM how to author, verify, patch, and compile YAANL | Any skill-capable agent harness |
| [`agents/`](../../agents/README.md) | Three decoupled AI-Native Engineer role specs (`aligner-agent.md`, `yaanl-programmer-agent.md`, `verifier-release-agent.md`) | Any multi-agent orchestrator |
| [`harness/`](../../harness/team_harness.py) | Real subprocess `StdioMCPClient`, `EngineeringTeamOrchestrator`, zero-dependency `OpenAICompatibleBackend`, and 5-phase closed-loop tests | Python 3.12 stdlib (zero external deps) |

---

## 2. YAANL MCP Server Tools & Resources

Start the zero-dependency stdio MCP server directly via:
```bash
bash ./mcp/run_mcp_server.sh
```
Or register [`mcp/mcp_config.json`](../../mcp/mcp_config.json) in your MCP host.

### Exposed MCP Tools (`8`)
| Tool Name | Layer | Function |
| :--- | :--- | :--- |
| `yaanl_parse` | Layer 1 | Parse `.yaanl` → `yaanl.ir/v1` + `spec_hash` + metadata-excluding `logical_hash` |
| `yaanl_format` | Layer 1 | Bijective Canonical IR round-trip formatting (`parse → print`) |
| `yaanl_verify` | Layer 1 | Full `RFC-0002 v1.2` static + contract verification → `PASSED` or `yaanl.diag/v1` |
| `yaanl_handoff_validate` | Layer 4 | `yaanl.handoff/v1` gate enforcing zero unresolved Typed Holes + `INTERFACE_ALIGNMENT` provenance |
| `yaanl_build` | Layer 2 | Compile verified Tier A unit via Rust/`rustc` → standalone native binary + `yaanl.bundle/v1` |
| `yaanl_run_native` | Layer 2 | Execute compiled standalone native binary against test vectors |
| `yaanl_self_drive_step` | Layer 4B | Stateful self-driving step with `E_SPEC_UNSAT` & `logical_hash` oscillation → `ESCALATE_TO_ALIGNMENT` |
| `yaanl_intervene_trace` | Layer 3/4 | `D0` trace replay to `seam_id`, pass-through KV-Cache reuse, or Path A immutable branch fork |

### Exposed MCP Resources (`3`)
- `yaanl://docs/ebnf-cheatsheet` — Concise `RFC-0002 v1.2` grammar and authoring rules
- `yaanl://examples/scenario1` — Golden Tier A Pricing Engine (`.yaanl`)
- `yaanl://examples/scenario2` — Golden Tier B Hybrid Risk Engine (`.yaanl`)

---

## 3. Running with Any LLM (`OpenAICompatibleBackend`)

Plug any OpenAI-compatible endpoint (OpenAI, Gemini OpenAI-compat, vLLM, Ollama, or local `llama.cpp` server) into `EngineeringTeamOrchestrator`:

```python
from harness import EngineeringTeamOrchestrator, OpenAICompatibleBackend, StdioMCPClient

backend = OpenAICompatibleBackend(
    base_url="http://localhost:11434/v1",  # or OpenAI/Gemini/vLLM endpoint
    api_key="",
    model_name="qwen2.5-coder:7b",
)

with StdioMCPClient() as mcp:
    team = EngineeringTeamOrchestrator(mcp, backend)
    report = team.deliver_requirement(
        "Build a Tier A discount calculator: orders > 0; VIP gets 10% off.",
        test_vectors=[(["100.0", "true"], "90", 0), (["100.0", "false"], "100", 0)],
    )
    print(report.status, report.binary_path)
```

---

## 4. Closed-Loop Multi-Agent Verification Suite

Run the complete test suite across all 4 prototype layers **plus** the live stdio MCP multi-agent 5-phase closed-loop team test:

```bash
pytest -v prototype/ harness/
```

The closed-loop test ([`harness/tests/test_closed_loop_team.py`](../../harness/tests/test_closed_loop_team.py)) exercises all five phases over real JSON-RPC 2.0 pipes and real `rustc` native builds:
1. **Phase A (Ambiguity Detection)**: Aligner flags `Typed Holes` → `NEEDS_ALIGNMENT` at Handoff Gate;
2. **Phase B (Surgical Micro-Iteration)**: Programmer writes buggy `Impl` (`8.0` vs. `5.0`) → `yaanl_self_drive_step` emits `yaanl.diag/v1` counterexample (`c_post_vip`, `minimal_dep_slice`) → Programmer surgically patches culprit node → `CONVERGED`;
3. **Phase C (Native Release)**: Verifier compiles via `yaanl_build` (`rustc -O`, zero AI runtime) and executes 4 native test vectors (including `ContractViolation` negative vector);
4. **Phase D (Human Debug Loop — Path A & Path B)**: Path A forks an immutable trace branch and invalidates stale KV-Cache via `yaanl_intervene_trace`; Path B evolves the unit to `@1.1.0` with `origin_trace_ref` provenance, rebuilds via `rustc`, and verifies updated native output;
5. **Phase E (Contradictory Spec Circuit Breaker)**: `E_SPEC_UNSAT` triggers immediate `ESCALATE_TO_ALIGNMENT` back to Layer 4A on step 1.
