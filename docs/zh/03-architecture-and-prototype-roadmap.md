# 概念架构与分阶段原型路线图

- **文档状态**：`BASELINE / DESIGN COMPLETE`（全套设计规范已闭环）
- **版本**：`1.1` *（依据 `RFC-0001`–`RFC-0006` 全部通过同步更新）*
- **权威版本**：英文版 [`docs/en/03-architecture-and-prototype-roadmap.md`](../en/03-architecture-and-prototype-roadmap.md)（如存在语义分歧，以英文版为准）

> **说明**：本文档汇总[需求基线决议 v1.0](./01-requirements-baseline-v1.0.md)与已通过的全部设计 RFC（[`RFC-0001`–`RFC-0006`](../rfcs/README.md)）确立的四层系统架构、分阶段工程路线图与原型目录布局，为**阶段 5（执行计划）**与**阶段 6（原型实现）**提供统一指引。

---

## 1. 端到端四层链路架构

YAANL 在多模态意图入口、形式化语言表达、混合静态编译与生产运行治理之间实施严格分层解耦：

```text
+-----------------------+
|      X 模态输入        |  人类自然语言 / 遗留源码 / 二进制 / MCP / API
+-----------------------+
            |
            v
+-------------------------------------------------------------------------+
|  层 4：外围接口工具链（RFC-0005 — 独立演进）                             |
|   [4A: 认知对齐与人类 Debug 多模态回流 (yaanl.debug_feedback/v1)]       |
|   [4B: 协议/MCP/二进制桥接 + I/O 录放桩 + 自驱控制面 MCP]               |
+-------------------------------------------------------------------------+
            |
            |  === 工程交接闸门 (yaanl.handoff/v1) ===
            |  （100% 通过语法与静态类型/契约合法校验；零未决空洞）
            v
+-------------------------------------------------------------------------+
|  层 1：YAANL 语言本体（RFC-0001、RFC-0002 v1.2）                        |
|   [不可变 Spec] + [@ai-hint] + [原子 SSA Impl] + [@doc]                 |
|   - 可形式化验证的确定性内核与精化类型系统                              |
|   - 显式概率推理原语（infer.seeded / infer.sample）                     |
|   - 功能性异常与确定性清理（assert / try-catch-finally）                |
|   - 开放四维记忆 Trait 句柄 + atomic(...) + 结构化并发 par ... join     |
+-------------------------------------------------------------------------+
            |
            v
+-------------------------------------------------------------------------+
|  层 2：混合 AOT 编译器与确定性运行时（RFC-0003、RFC-0004）              |
|   [静态验证器与纯度分级器 (Tier A / B / C)]                             |
|   [确定性下沉编译 --> Rust / LLVM 原生机器码 / WASM32]                  |
|   [正交三态载体 ABI (Hit / Miss / Reject) + 覆盖优先级原语]             |
|   [双轴产物清单 (.yaanlb) + 原始确定性分级 (D0 / D1 / D2)]              |
|   [中立重编译/转写工具 + 原语事件总线]                                  |
+-------------------------------------------------------------------------+
            |
            v
+-------------------------------------------------------------------------+
|  层 3：标准库、业务工程套件与 .yaanlp 生态（RFC-0004、RFC-0006）        |
|   [开放四维记忆容器库 (Exact/Trace/Working/Semantic/Latent)]            |
|   [自由组合载体拓扑 (OverlayChain/VerifyCascade/Consensus)]             |
|   [外挂业务可观测包 (jlog-yaanl) + Saga + 沙箱 + yaanl.lock 双轴解析]   |
+-------------------------------------------------------------------------+
```

---

## 2. 复合载体装配与成本平衡发布模型（`RFC-0003`、`RFC-0006`）

层 2 仅提供统一 **`Hit / Miss / Reject`** 单载体 ABI、确定性覆盖优先级与重型载体显存懒加载策略（`eager`、`lazy`、`on_demand_swap`）；具体业务拓扑（`OverlayChain`、`VerifyCascade`、`ConsensusVote`、`ShadowCompare` 等）由 AI 程序员基于层 3 套件自由组合、调试压测后定版上线。

```text
确定性覆盖优先级（由高到低）
  1. L1 显式硬编码逻辑          （小版本热修，零推理成本，100% 确定性）
  2. L2 外部 KG / 规则补丁      （高频知识更新，结构化精确检索）
  3. L3 蒸馏/微调权重子矩阵     （大版本效率优化，低能耗紧凑推理）
  4. L4 基座模型推理            （仅在显式声明的 Tier C 开放语义边界内兜底）
```

- **`dev` 模式**：跳过耗时的权重蒸馏环节，快速验证契约、确定性逻辑与断言。
- **`hotfix` 模式**：复用已冻结的大版本 L3 权重，秒级增量重编 L1 硬编码或 L2 KG 补丁。
- **`release` 模式**：执行全量成本最优装配（含按需大版本蒸馏/子矩阵训练）、保真度闸门验收与双轴产物认证（`yaanl.bundle/v1`）。

---

## 3. 分阶段交付路线图（响应 `2.3` 决议）

六份设计 RFC（`RFC-0001`–`RFC-0006`）已定义完整终态，工程落地按三阶段交付可验证垂直切片（以[典型场景与应用参考指南](./04-scenarios-and-application-guide.md)作为黄金验收用例）：

### Phase 1 — 核心形式化闭环与最小端到端原型（MVP）
- **覆盖规范**：`RFC-0001`、`RFC-0002 (v1.2)` 以及 `RFC-0003` / `RFC-0004` 核心子集。
- **工程范围**：
  - `prototype/core/`（Python）：LL(1) 解析器、`.yaanl ↔ yaanl.ir/v1` 双向无损转换、剥离双注释的 `logical_hash`、静态 SSA/类型/计算域/纯度检查器、`yaanl.diag/v1` 结构化诊断输出及 Z3 SMT 契约校验接口。
  - `prototype/compiler/`（Python → Rust）：Tier A 纯符号 `yaanl.ir/v1` 下沉生成独立 Rust 源码并编译为原生机器码 / WASM32（零 AI 运行时），同步生成 `yaanl.bundle/v1` 双轴清单与模拟 `Hit/Miss/Reject` 载体 ABI。
  - `prototype/stdlib/`：基础记忆容器（`ExactStore`、带 $L_{\text{eff}}$ 越界拦截的 `WorkingBuffer`、`TraceLog`）、`atomic(...)` 暂存回滚运行时、`yaanl.trace/v1` 轨迹录制器与原语事件总线。

### Phase 2 — 多载体装配、`.yaanlp` 业务包、工程套件与接口 MVP
- **覆盖规范**：完整 `RFC-0003`、`RFC-0004`、`RFC-0005` 及核心 `RFC-0006`。
- **工程范围**：
  - 可插拔 L1/L2/L3 载体构建（`dev` / `hotfix` / `release`）、层 3 `OverlayChain` 与 `VerifyCascade` 组合器、带可量化边界的 `SemanticMemory` / `GraphMemory`。
  - `.yaanlp` 打包器、`Spec-Only` 存根生成、`yaanl.lock` 双轴依赖解析、WASM/WIT 原生插件桥接，以及订阅事件总线的示例 `jlog-yaanl` 分级日志包。
  - `prototype/interface/`：`yaanl.handoff/v1` 交接闸门校验器、带强制 I/O 录放桩的 MCP/REST `ToolRef` 桥接，以及带 `ESCALATE_TO_ALIGNMENT` 熔断的 MCP 工具链自驱控制面。

### Phase 3 — 复合蒸馏流水线、结构化并发与跨代自动转写
- **覆盖规范**：高阶 `RFC-0003`、`RFC-0004`、`RFC-0005`、`RFC-0006`。
- **工程范围**：
  - 完整的大版本蒸馏 + 小版本 KG/硬编码热覆盖复合流水线及 `on_demand_swap` 显存懒加载。
  - 结构化确定性 `par ... join` 并发与 `logical_seq` 重放，以及 `D0` 确定性等级下的 `LatentMemory` 持久 KV-Cache / 快权重记忆接入。
  - 端到端人类业务 Debug 多模态回流工作流（`yaanl.debug_feedback/v1` 路径 A 与路径 B）及锁定 `spec_hash` 的自动化 `yaanl rewrite` 回归验收。

---

## 4. 原型工作区布局

`prototype/` 目录为与四层架构对齐的实验性工程工作区。依据[治理规范与原型易变性策略](./00-governance-and-process.md)，**所有原型模块在迭代过程中均可随时被完全推翻、重写或替换**。

```text
prototype/
├── README.md        # 原型规则、当前状态索引与模块生命周期登记表
├── core/            # 层 1：RFC-0002 v1.2 解析器、Canonical IR、验证器与诊断原型（Python MVP）
├── compiler/        # 层 2：RFC-0003 Rust/WASM 下沉编译、载体 ABI、双轴清单与运行时原型
├── stdlib/          # 层 3：RFC-0004/0006 记忆容器库、atomic 运行时、事件总线与业务套件原型
└── interface/       # 层 4：RFC-0005 交接闸门、MCP/ToolRef 录放桩与人机 Debug 闭环原型
```

---

## 5. 紧接下一步（进入阶段 5：执行计划 & 阶段 6：原型实现）

随着全套六份设计规范（`RFC-0001`–`RFC-0006`）全部通过，**阶段 4（设计）正式收官**，下一步直接转入 **阶段 5（执行计划）** 与 **阶段 6（Phase 1 垂直切片原型实现）**：

1. 制定可落地的 **Phase 1 执行计划**，以[典型场景与应用参考指南](./04-scenarios-and-application-guide.md)中的 **场景 1（Tier A 纯符号退化机器码）** 与 **场景 2（混合风控单元）** 为黄金验收用例，拆解 `prototype/core/` 与 `prototype/compiler/` 里程碑；
2. 优先实现并跑通 `prototype/core/`（Python 解析器 + 双向 `yaanl.ir/v1` + 静态检查器 + `yaanl.diag/v1`），用实测代码反推验证 `RFC-0002 v1.2` 的完备性后再推进下游层级。
