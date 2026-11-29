# YAANL Multi-Agent Engineering Team Roles

These portable role definitions allow **any multi-agent LLM orchestration system** (or the built-in `harness/` runner) to operate as a coordinated team of AI-Native Engineers mapped directly onto YAANL's 4-layer architecture:

| Agent Role | File | YAANL Layer Owned | Primary MCP Tools Used |
| :--- | :--- | :--- | :--- |
| **Cognitive Aligner Agent** | [`aligner-agent.md`](./aligner-agent.md) | Layer 4A (Alignment & Debug Feedback) | `yaanl_handoff_validate`, `resources/read` |
| **AI-Native Programmer Agent** | [`yaanl-programmer-agent.md`](./yaanl-programmer-agent.md) | Layer 1 & 2 (Core Coding & Verification) | `yaanl_verify`, `yaanl_self_drive_step`, `yaanl_format`, `yaanl_parse` |
| **Verifier & Release Agent (AI-PM)** | [`verifier-release-agent.md`](./verifier-release-agent.md) | Layer 2 & 3 (Build, Native Eval, Replay & Internal Control) | `yaanl_build`, `yaanl_run_native`, `yaanl_intervene_trace` |
