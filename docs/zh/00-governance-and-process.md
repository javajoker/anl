# 治理规范、工程流程与文档约定

> **权威版本声明**：本项目（YAANL，AI-Native Language）以 `docs/en/` 目录下的英文文档作为唯一权威规范（Canonical Source of Truth）。`docs/zh/` 目录下的中文文档为同步配套版本，便于以中文进行宽语义泛化讨论与对齐。如中英文版本存在任何语义差异或歧义，**一律以英文文档为准**。

---

## 1. 流程建立目的

设计一门 AI 原生编程语言横跨形式语言理论、编译器工程、机器学习系统与软件架构。自然语言讨论往往在宏观语义上达成一致，却在关键术语精度与系统边界上暗藏歧义。

为避免概念漂移与过早的工程锁定，本仓库的所有工作严格遵循**六阶段工程生命周期**。

---

## 2. 六阶段工程生命周期

每个主要里程碑、子系统或 RFC 均按以下顺序推进：

```text
[1. 讨论 Discussion] --> [2. 评审 Review] --> [3. 决议 Resolution] --> [4. 设计 Design] --> [5. 执行 Execution] --> [6. 实现 Implementation]
         ^                     |                     |
         |_____(迭代收敛)______|                     +--> 冻结基线 / 通过的 RFC
```

1. **讨论（Discussion）**
   - 探索问题空间、需求边界、工程权衡与第一性原理假设。
   - 鼓励利用中文的语义泛化能力发散思路，不急于陷入过早的语法细节锁定。
2. **评审（Review）**
   - 进行对抗性的架构与理论评审。
   - 识别需求中的逻辑矛盾、隐性假设、不可实现的承诺、不可量化的指标以及缺失的系统支柱。
3. **决议（Resolution）**
   - 消解分歧并锁定精确的定性定义、量化验收口径、系统层级边界与明确的非目标（Non-Goals）。
   - 产出：冻结后的基线文档或通过的 RFC，写入 `docs/en/`（并同步至 `docs/zh/`）。
4. **设计（Design）**
   - 严格依据已通过的决议，推导形式化规范、语言语义、编译器中间表示（IR）、接口契约与验证策略。
5. **执行（Execution）**
   - 将通过的设计拆解为分阶段工程计划、验证基准与原型里程碑。
6. **实现（Implementation）**
   - 严格依照通过的规范与验收标准进行编码实现、验证与迭代。

---

## 3. 原型易变性与推翻重来策略

为支撑后续文档推演与工程落地验证，本仓库在 `docs/` 之外维护独立的 `prototype/` 原型工作区。

`prototype/` 中的每一个模块均受显式的**生命周期成熟度标签**约束：

| 状态标签 | 含义 | 稳定性承诺 |
| :--- | :--- | :--- |
| `CONCEPT` | 与概念架构对齐的目录或接口占位 | 无；随时可能重命名、合并或移除 |
| `PROTOTYPE` | 用于验证规范或技术假设的实验性代码 | **明确不稳定**；随设计演进可能被完全推翻、重写或废弃 |
| `DRAFT-SPEC` | 跟踪草案阶段 Design RFC 的实现 | 预期存在无提前通知的破坏性变更 |
| `BASELINE` | 已通过冻结决议与设计规范验收的基线实现 | 变更必须经过正式 RFC 评审与回归验证 |

> **核心原则**：原型实现的职责是**服务并压测规范**，绝不能反向绑架或悄然篡改已批准的规范。若原型暴露出规范缺陷，必须回到 **讨论 → 评审 → 决议** 流程修正规范。

---

## 4. 文档结构与同步规则

```text
docs/
├── en/                                       # 权威英文文档（Canonical Source of Truth）
│   ├── 00-governance-and-process.md          # 本文档英文版
│   ├── 01-requirements-baseline-v1.0.md      # 冻结的需求基线决议 v1.0
│   ├── 02-glossary-and-terminology.md        # 权威双语精确术语表
│   ├── 03-architecture-and-prototype-roadmap.md
│   ├── 04-scenarios-and-application-guide.md # 典型场景与原型实现参考指南
│   ├── 05-phase1-execution-plan.md           # 阶段 5 执行计划（M1..M4）
│   └── 06-agent-harness-and-mcp-guide.md     # Agent Harness、Skills 与 MCP 接入指南
├── rfcs/                                     # 权威英文设计 RFC（RFC-0001..0006）
└── zh/                                       # 同步中文配套文档（与 en/ 及 rfcs/ 一一对应）
    ├── 00-governance-and-process.md
    ├── 01-requirements-baseline-v1.0.md
    ├── 02-glossary-and-terminology.md
    ├── 03-architecture-and-prototype-roadmap.md
    ├── 04-scenarios-and-application-guide.md
    ├── 05-phase1-execution-plan.md
    ├── 06-agent-harness-and-mcp-guide.md
    └── rfcs/                                 # 同步中文配套 RFC
```

### 同步规则
- 任何规范性修改**必须**以 `docs/en/` 或 `docs/rfcs/` 为准优先更新（或在同一提交中同步更新 `docs/zh/`）。
- 每份文档在文首标明 **文档状态**、**版本号** 与 **权威版本路径**。
- 冻结基线（如 `v1.0`）发生修订时，需清晰递增版本号并在修订记录中注明变更原因。
