# Agent Harness、Skills 与 MCP 接入指南

- **文档状态**：`REFERENCE GUIDE / ACTIVE PROTOTYPE`
- **版本**：`1.0`
- **权威版本**：英文版 [`docs/en/06-agent-harness-and-mcp-guide.md`](../en/06-agent-harness-and-mcp-guide.md)（如存在语义分歧，以英文版为准）
- **规范锚点**：[`RFC-0005`](./rfcs/RFC-0005-interface-toolchain-handoff.md)（工具链自驱控制面与人机闭环）、[`05-phase1-execution-plan.md`](./05-phase1-execution-plan.md)

> **目标**：让**任意 LLM 或 Agentic IDE**（Antigravity、Claude Code、Codex、Cursor、Gemini CLI 或自托管开源模型）开箱即用地发现、连接并全链路驱动 YAANL 四层原型，既可作为单个 AI-Native 工程师工作，也可编排为多角色工程师团队协同交付。

---

## 1. 仓库 AI 赋能资产一览

| 目录 | 职责 | 通用性 |
| :--- | :--- | :--- |
| [`mcp/`](../../mcp/mcp_config.json) | 标准 JSON-RPC 2.0 / MCP `2024-11-05` Stdio 服务器启动脚本（`run_mcp_server.sh`）与客户端配置（`mcp_config.json`） | 兼容任意 MCP 客户端 / IDE |
| [`skills/yaanl-engineer/`](../../skills/yaanl-engineer/SKILL.md) | 便携 `SKILL.md` + `RFC-0002 v1.2` EBNF 速查表，指导任意 LLM 规范编写、校验、定点修复与编译 YAANL | 兼容任意支持 Skill 的 Agent 框架 |
| [`agents/`](../../agents/README.md) | 三个解耦的 AI-Native 工程师角色规范（认知对齐师 `aligner`、核心程序员 `yaanl-programmer`、验证发布官 `verifier-release`） | 兼容任意多智能体编排框架 |
| [`harness/`](../../harness/team_harness.py) | 真实子进程 `StdioMCPClient`、多角色团队编排器 `EngineeringTeamOrchestrator`、零依赖 `OpenAICompatibleBackend` 及 5 阶段闭环测试 | 纯 Python 3.12 标准库（零外部依赖） |

---

## 2. YAANL MCP 工具链控制面（Tools & Resources）

直接启动零依赖 Stdio MCP 服务器：
```bash
bash ./mcp/run_mcp_server.sh
```
或将 [`mcp/mcp_config.json`](../../mcp/mcp_config.json) 注册至任意 MCP 宿主客户端。

### 暴露的 8 个核心 MCP 工具
| 工具名称 | 所属层 | 核心能力 |
| :--- | :--- | :--- |
| `yaanl_parse` | 层 1 | 解析 `.yaanl` → `yaanl.ir/v1` + `spec_hash` + 剥离双注释的 `logical_hash` |
| `yaanl_format` | 层 1 | 双射规范 IR 往返格式化（`parse → print`） |
| `yaanl_verify` | 层 1 | 全量 `RFC-0002 v1.2` 静态与契约校验 → `PASSED` 或结构化 `yaanl.diag/v1` |
| `yaanl_handoff_validate` | 层 4 | `yaanl.handoff/v1` 工程交接闸门：拦截未决空洞并注入 `INTERFACE_ALIGNMENT` 血缘 |
| `yaanl_build` | 层 2 | 通过 Rust/`rustc` 将 Tier A 单元编译为独立原生机器码二进制 + `yaanl.bundle/v1` |
| `yaanl_run_native` | 层 2 | 执行编译后的独立原生二进制并返回精确输出与退出码 |
| `yaanl_self_drive_step` | 层 4B | 带 `E_SPEC_UNSAT` 与 `logical_hash` 震荡检测的有状态自驱步进 → `CONVERGED`/`CONTINUE`/`ESCALATE_TO_ALIGNMENT` |
| `yaanl_intervene_trace` | 层 3/4 | `D0` 轨迹重放至 `seam_id`，支持只审不改复用 KV-Cache 或路径 A 分叉介入与下游缓存失效 |

### 暴露的 3 个 MCP 资源
- `yaanl://docs/ebnf-cheatsheet` —— 精简 `RFC-0002 v1.2` 文法与编码速查
- `yaanl://examples/scenario1` —— 黄金场景 1：Tier A 确定性计价引擎（`.yaanl`）
- `yaanl://examples/scenario2` —— 黄金场景 2：Tier B 混合风控引擎（`.yaanl`）

---

## 3. 接入任意外部或本地 LLM（`OpenAICompatibleBackend`）

通过 `OpenAICompatibleBackend`（基于标准库 `urllib`）可将 OpenAI、Gemini OpenAI 兼容端点、vLLM、Ollama 或本地 `llama.cpp` 服务直接接入团队编排器：

```python
from harness import EngineeringTeamOrchestrator, OpenAICompatibleBackend, StdioMCPClient

backend = OpenAICompatibleBackend(
    base_url="http://localhost:11434/v1",  # 可替换为任意 OpenAI 兼容端点
    api_key="",
    model_name="qwen2.5-coder:7b",
)

with StdioMCPClient() as mcp:
    team = EngineeringTeamOrchestrator(mcp, backend)
    report = team.deliver_requirement(
        "构建 Tier A 折扣计算器：订单金额 > 0，VIP 打九折。",
        test_vectors=[(["100.0", "true"], "90", 0), (["100.0", "false"], "100", 0)],
    )
    print(report.status, report.binary_path)
```

---

## 4. 多 AI-Native 工程师团队 5 阶段闭环测试

运行覆盖全四层原型与真实 Stdio MCP 多智能体团队闭环的全量测试：

```bash
pytest -v prototype/ harness/
```

闭环测试（[`harness/tests/test_closed_loop_team.py`](../../harness/tests/test_closed_loop_team.py)）通过真实 JSON-RPC 2.0 管道与真实 `rustc` 原生编译完整验证 5 个工程阶段：
1. **阶段 A（歧义暴露）**：认知对齐师识别缺失费率空洞 → 交接闸门返回 `NEEDS_ALIGNMENT`；
2. **阶段 B（外科手术式微迭代）**：程序员初版实现误写 VIP 运费为 `8.0` → `yaanl_self_drive_step` 返回 `yaanl.diag/v1` 反例（`c_post_vip`、`minimal_dep_slice`）→ 程序员定点修正对应 SSA 节点为 `5.0` → 第 2 轮 `CONVERGED`；
3. **阶段 C（原生编译与回归）**：验证发布官调用 `yaanl_build`（`rustc -O`，零 AI 运行时）并在原生二进制上跑通 4 组正负测试向量（含 `ContractViolation` 拦截）；
4. **阶段 D（人类业务 Debug 双路径闭环）**：路径 A 经 `yaanl_intervene_trace` 派生不可变分叉轨迹并失效下游旧 KV-Cache；路径 B 携带 `origin_trace_ref` 演进至 `@1.1.0` 并经 `rustc` 重编实测输出新运费 `3.0`；
5. **阶段 E（矛盾规范熔断）**：面对 `x > 100 && x < 50` 矛盾需求，`E_SPEC_UNSAT` 在第 1 轮即触发 `ESCALATE_TO_ALIGNMENT` 回流层 4A。
