# YAANL — Yet Another AI-Native Language（AI 原生编程语言）

> **Language / 语言**: [English (Authoritative)](./README.md) | **简体中文（配套版本）**
>
> **权威版本声明**：本项目的英文文档（`README.md` 与 `docs/en/`）为唯一权威规范。中文文档用于宽语义交流与配套阅读；如存在任何表述差异或歧义，**一律以英文版本为准**。

---

## 项目简介

**YAANL（Yet Another AI-Native Language）** 是一门从第一性原理出发、围绕 **AI/LLM 推理与思维特点**（而非人类工作记忆习惯）正向设计的严谨、无歧义、可形式化验证的编程语言及配套工具链体系。

YAANL 在架构上清晰隔离以下四类能力：
- **可形式化验证的确定性计算**：编译为高效、低能耗的传统机器语言执行；
- **显式声明的概率神经网络推理**（类比 `Math.random()`）：结合确定性断言/异常原语（`assert` / `Exception`）、同构目标环境指纹及成本最优的多载体装配（硬编码、KG/RAG、微调子矩阵或独立蒸馏子模型），保证执行一致性与可控演进；
- **显式记忆容器标准库**（类比 `Set` / `Map` / `List`）：由 AI 程序员按业务显式选用，各自固化可定性、可量化的保真度与能力边界；
- **独立演进的外围接口工具链**：负责自然语言、传统代码、机器可执行程序、API 及 MCP 等多模态的认知对齐与交互适配，与语言本体严格解耦。

---

## 当前工程阶段

```text
[x] 1. 讨论  -->  [x] 2. 评审  -->  [x] 3. 决议（需求基线 v1.0 已冻结）
                                                |
                                                v
[x] 4. 设计（RFC-0001..0006 全部通过）  -->  [x] 5. 执行计划  -->  [x] 6. Phase 1 原型实现（M1–M4 全部完成）
```

- **已冻结基线**：[需求基线决议 v1.0](./docs/zh/01-requirements-baseline-v1.0.md)（英文权威版：[`docs/en/01-requirements-baseline-v1.0.md`](./docs/en/01-requirements-baseline-v1.0.md)）
- **已通过设计 RFC（`RFC-0001`–`RFC-0006` — 设计阶段已收官）**：
  - [`RFC-0001` — AI 原生思维范式与语言本体核心特性](./docs/zh/rfcs/RFC-0001-ai-native-cognitive-paradigm.md)（英文权威版：[`docs/rfcs/RFC-0001-ai-native-cognitive-paradigm.md`](./docs/rfcs/RFC-0001-ai-native-cognitive-paradigm.md)）
  - [`RFC-0002`（`v1.2`）— 核心形式文法、类型系统与规范 IR](./docs/zh/rfcs/RFC-0002-core-grammar-type-system-ir.md)（英文权威版：[`docs/rfcs/RFC-0002-core-grammar-type-system-ir.md`](./docs/rfcs/RFC-0002-core-grammar-type-system-ir.md)）
  - [`RFC-0003` — 混合 AOT 编译器、正交载体原语与确定性下沉编译](./docs/zh/rfcs/RFC-0003-hybrid-aot-compiler-carriers.md)（英文权威版：[`docs/rfcs/RFC-0003-hybrid-aot-compiler-carriers.md`](./docs/rfcs/RFC-0003-hybrid-aot-compiler-carriers.md)）
  - [`RFC-0004` — 开放记忆容器契约、混合原子组合、轨迹重放与血缘溯源](./docs/zh/rfcs/RFC-0004-memory-contracts-trace-provenance.md)（英文权威版：[`docs/rfcs/RFC-0004-memory-contracts-trace-provenance.md`](./docs/rfcs/RFC-0004-memory-contracts-trace-provenance.md)）
  - [`RFC-0005` — 外围多模态接口工具链、工程交接闸门与人机闭环工作流](./docs/zh/rfcs/RFC-0005-interface-toolchain-handoff.md)（英文权威版：[`docs/rfcs/RFC-0005-interface-toolchain-handoff.md`](./docs/rfcs/RFC-0005-interface-toolchain-handoff.md)）
  - [`RFC-0006` — `.yaanlp` 业务包生态、双轴依赖仓库与结构化确定性并发](./docs/zh/rfcs/RFC-0006-package-ecosystem-concurrency.md)（英文权威版：[`docs/rfcs/RFC-0006-package-ecosystem-concurrency.md`](./docs/rfcs/RFC-0006-package-ecosystem-concurrency.md)）
- **场景与执行参考**：[典型场景与应用参考指南](./docs/zh/04-scenarios-and-application-guide.md)（阶段 5/6 自包含工程入口）

---

## 四层架构总览

```text
X 模态输入（人类自然语言 / 传统代码 / 机器程序 / MCP / API）
      |
      v
[层 4] 外围接口工具链          （认知对齐与意图逼近 + 协议适配，独立演进）
      |  --- 工程交接闸门（100% 语法与静态类型合法的 YAANL 程序）---
      v
[层 1] YAANL 语言本体            （形式化确定性内核 + 显式概率/异常原语 + 规范/实现分离）
      |
      +---> [层 2] 混合 AOT 编译器与确定性运行时
      |      （传统机器码 + 多载体装配 + 覆盖优先级 + 双轴版本 + 跨代转写）
      |
      +---> [层 3] 标准库与工程治理套件
             （显式记忆容器 + 重试/Saga 补偿 + 沙箱鉴权 + 预算熔断 + 审计）
```

---

## 文档索引

| 文档 | 英文权威版（Canonical） | 中文配套版（Companion） | 状态 |
| :--- | :--- | :--- | :--- |
| 治理规范与工程流程 | [`docs/en/00-governance-and-process.md`](./docs/en/00-governance-and-process.md) | [`docs/zh/00-governance-and-process.md`](./docs/zh/00-governance-and-process.md) | `BASELINE` |
| 需求基线决议 v1.0 | [`docs/en/01-requirements-baseline-v1.0.md`](./docs/en/01-requirements-baseline-v1.0.md) | [`docs/zh/01-requirements-baseline-v1.0.md`](./docs/zh/01-requirements-baseline-v1.0.md) | `RESOLVED / BASELINE` |
| 权威双语精确术语表（`v1.1`） | [`docs/en/02-glossary-and-terminology.md`](./docs/en/02-glossary-and-terminology.md) | [`docs/zh/02-glossary-and-terminology.md`](./docs/zh/02-glossary-and-terminology.md) | `BASELINE` |
| 概念架构与分阶段路线图（`v1.1`） | [`docs/en/03-architecture-and-prototype-roadmap.md`](./docs/en/03-architecture-and-prototype-roadmap.md) | [`docs/zh/03-architecture-and-prototype-roadmap.md`](./docs/zh/03-architecture-and-prototype-roadmap.md) | `BASELINE` |
| 典型场景与应用参考指南 | [`docs/en/04-scenarios-and-application-guide.md`](./docs/en/04-scenarios-and-application-guide.md) | [`docs/zh/04-scenarios-and-application-guide.md`](./docs/zh/04-scenarios-and-application-guide.md) | `REFERENCE` |
| Phase 1 执行计划（`M1`–`M4`） | [`docs/en/05-phase1-execution-plan.md`](./docs/en/05-phase1-execution-plan.md) | [`docs/zh/05-phase1-execution-plan.md`](./docs/zh/05-phase1-execution-plan.md) | `ACTIVE` |
| Agent Harness、Skills 与 MCP 接入指南 | [`docs/en/06-agent-harness-and-mcp-guide.md`](./docs/en/06-agent-harness-and-mcp-guide.md) | [`docs/zh/06-agent-harness-and-mcp-guide.md`](./docs/zh/06-agent-harness-and-mcp-guide.md) | `ACTIVE` |
| `RFC-0001`：AI 原生思维范式与语言特性 | [`docs/rfcs/RFC-0001-ai-native-cognitive-paradigm.md`](./docs/rfcs/RFC-0001-ai-native-cognitive-paradigm.md) | [`docs/zh/rfcs/RFC-0001-ai-native-cognitive-paradigm.md`](./docs/zh/rfcs/RFC-0001-ai-native-cognitive-paradigm.md) | `ACCEPTED` |
| `RFC-0002`（`v1.2`）：核心形式文法、类型系统与规范 IR | [`docs/rfcs/RFC-0002-core-grammar-type-system-ir.md`](./docs/rfcs/RFC-0002-core-grammar-type-system-ir.md) | [`docs/zh/rfcs/RFC-0002-core-grammar-type-system-ir.md`](./docs/zh/rfcs/RFC-0002-core-grammar-type-system-ir.md) | `ACCEPTED` |
| `RFC-0003`：混合 AOT 编译器与正交载体原语 | [`docs/rfcs/RFC-0003-hybrid-aot-compiler-carriers.md`](./docs/rfcs/RFC-0003-hybrid-aot-compiler-carriers.md) | [`docs/zh/rfcs/RFC-0003-hybrid-aot-compiler-carriers.md`](./docs/zh/rfcs/RFC-0003-hybrid-aot-compiler-carriers.md) | `ACCEPTED` |
| `RFC-0004`：开放记忆契约、原子组合与轨迹重放 | [`docs/rfcs/RFC-0004-memory-contracts-trace-provenance.md`](./docs/rfcs/RFC-0004-memory-contracts-trace-provenance.md) | [`docs/zh/rfcs/RFC-0004-memory-contracts-trace-provenance.md`](./docs/zh/rfcs/RFC-0004-memory-contracts-trace-provenance.md) | `ACCEPTED` |
| `RFC-0005`：外围接口工具链、交接闸门与人机闭环 | [`docs/rfcs/RFC-0005-interface-toolchain-handoff.md`](./docs/rfcs/RFC-0005-interface-toolchain-handoff.md) | [`docs/zh/rfcs/RFC-0005-interface-toolchain-handoff.md`](./docs/zh/rfcs/RFC-0005-interface-toolchain-handoff.md) | `ACCEPTED` |
| `RFC-0006`：`.yaanlp` 业务包生态与结构化确定性并发 | [`docs/rfcs/RFC-0006-package-ecosystem-concurrency.md`](./docs/rfcs/RFC-0006-package-ecosystem-concurrency.md) | [`docs/zh/rfcs/RFC-0006-package-ecosystem-concurrency.md`](./docs/zh/rfcs/RFC-0006-package-ecosystem-concurrency.md) | `ACCEPTED` |
| 设计 RFC 索引 | [`docs/rfcs/README.md`](./docs/rfcs/README.md) | — | `COMPLETE` |

---

## 仓库目录与原型说明

```text
.
├── README.md              # 项目总览（英文权威版）
├── README.zh.md           # 项目总览（中文配套版）
├── docs/
│   ├── en/                # 英文权威规范、场景与接入指南
│   ├── zh/                # 同步中文配套文档
│   └── rfcs/              # 设计与技术 RFC（RFC-0001..0006 全部通过）
├── mcp/                   # 标准 Stdio MCP 服务器启动脚本与配置
├── skills/                # 通用 LLM 技能包（skills/yaanl-engineer/SKILL.md）
├── agents/                # 多 AI-Native 工程师团队角色规范
├── harness/               # 通用 LLM 驱动框架、StdioMCPClient 与闭环测试
└── prototype/             # 实验性四层原型工作区（不稳定 / 随时可能推翻重写）
    ├── README.md          # 原型模块成熟度登记表与易变性规则
    ├── core/              # 层 1 原型（M1）
    ├── compiler/          # 层 2 原型（M2）
    ├── stdlib/            # 层 3 原型（M3）
    └── interface/         # 层 4 原型与 MCP 服务器（M4）
```

> **原型易变性提示**：`prototype/` 目录用于支撑后续文档推演与工程实验。其中所有模块均处于**明确不稳定状态**，随着设计 RFC 的推进可能随时被完全推翻、重写或替换。当前状态见 [`prototype/README.md`](./prototype/README.md)。
