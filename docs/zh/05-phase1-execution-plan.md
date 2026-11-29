# Phase 1 执行计划（垂直切片原型）

- **文档状态**：`ACCEPTED / 阶段 5 执行计划`
- **版本**：`1.0`
- **权威版本**：英文版 [`docs/en/05-phase1-execution-plan.md`](../en/05-phase1-execution-plan.md)（如存在语义分歧，以英文版为准）
- **规范锚点**：[需求基线决议 v1.0](./01-requirements-baseline-v1.0.md)、[`RFC-0001`–`RFC-0006`](../rfcs/README.md)、[典型场景与应用参考指南](./04-scenarios-and-application-guide.md)

> **原型易变性声明**：Phase 1 期间落于 `prototype/` 的全部代码均标记为 `PROTOTYPE`（见[治理规范与原型易变性策略](./00-governance-and-process.md#3-原型易变性与推翻重来策略)），随着实测反推随时允许完全推翻、重写或替换。

---

## 1. 本地工具链与零摩擦验证基线

- **主原型语言**：Python `3.12+` 标准库 + `pytest`（核心原型零第三方 Python 依赖，预留可选 Z3 SMT 适配器插槽）。
- **原生下沉目标**：直接调用本地 `rustc` / `cargo` 工具链，实测验证 Tier A 纯符号单元由 `yaanl.ir/v1` 编译为独立原生机器码可执行文件（零 AI 运行时依赖）。

---

## 2. 四个顺序递进里程碑（`M1` → `M4`）

每个里程碑独立闭环、全量通过 `pytest` 验收并独立 Git Commit 后再进入下一里程碑。

### 里程碑 `M1`：`prototype/core/` —— `RFC-0002 v1.2` 前端、双射规范 IR 与静态验证器
- **交付物**：
  - `lexer.py` / `parser.py`：严格实现 `RFC-0002 v1.2` 无歧义 LL(1) 解析器（覆盖 `unit`、`domain`、`tier`、`deps`[`unit`/`pkg`/`carrier`/`mem`/`tool`]、`types`[`record`/`sum`]、`spec`[`in`/`out`/`pre`/`post`/`raises`]、前置 `@ai-hint`、`impl` 原子 SSA + `match`/`loop`/`try-catch-finally`/`atomic`/`par ... join`/`infer`/`seam`/`mem.*`、后置 `@doc`）。
  - `ir.py` / `printer.py`：`.yaanl ↔ yaanl.ir/v1` 双射无损转换与美化打印 + 确定性 SHA-256 `logical_hash`（**严格排除 `@ai-hint` 与 `@doc`**）。
  - `checker.py` / `diagnostics.py`：SSA 单赋值与支配检查、强静态类型检查（零隐式转换/零隐式 `null`）、计算域偏序格与 Tier A/B/C 静态纯度规则、开放 `MemTrait` 下 `atomic(...)` 对 `Compensable` 容器的 `on_abort` 静态检查、内置可判定契约校验器（预留 Z3 插槽）及 `yaanl.diag/v1` 结构化诊断输出。
  - `cli.py`：`parse | format | hash | verify` 命令行入口。
- **量化验收标准**：
  - 黄金用例 **场景 1**（`pricing.calc_discount@1.0.0`）与 **场景 2**（`risk.assess_order@1.0.0`）解析与静态验证 `100%` 通过；
  - 往返同构 `parse(print(ir)) == ir` 达 `100%`；修改 `@ai-hint` 或 `@doc` 后 `logical_hash` `100%` 不变；
  - 负向测试集（SSA 重复定义、Tier A 域越界、`Compensable` 缺 `on_abort`、后置契约未证反例）100% 精准输出 `yaanl.diag/v1` 与 `culprit_nodes`。

### 里程碑 `M2`：`prototype/compiler/` —— Tier A 原生下沉 Rust 编译与正交载体 ABI
- **交付物**：
  - `rust_lowering.py`：将校验通过的 `tier A`（`domain pure`）`yaanl.ir/v1` 下沉生成无警告 Rust 源码及轻量 CLI 运行外壳。
  - `bundler.py`：调用本地 `rustc` 编译出独立原生二进制可执行文件，并产出 `yaanl.bundle/v1` 双轴清单（Tier A 时 `base_model_weight_hash: null`）。
  - `carrier_abi.py`：层 2 正交三态 `CarrierResult (Hit | Miss | Reject)` 参考 ABI + 层 3 `OverlayChain`（`L1 > L2 > L3 > L4`）确定性短路校验。
- **量化验收标准**：
  - **场景 1** 跑通 `.yaanl → yaanl.ir/v1 → .rs → 本地原生二进制`，脱离 AI 运行时独立运行测试向量通过；
  - `OverlayChain` 验证 L1/L2 `Hit` 与 `Reject` 100% 确定性短接压制 L3/L4。

### 里程碑 `M3`：`prototype/stdlib/` —— 开放四维记忆容器、`atomic` 回滚、轨迹重放与事件总线
- **交付物**：
  - `memory.py`：开放四维记忆能力 Trait 注册表 + `ExactStore`、`TraceLog`、`WorkingBuffer`（强制 $L_{\text{eff}}$ 越界抛 `BoundExceeded`）及模拟外置 `SemanticMemory`（`Compensable`）。
  - `atomic_runtime.py`：单调 `logical_seq` 暂存提交与异常 `100%` 回滚引擎，支持 `atomic(...) [on_abort (...)]`。
  - `trace_replay.py` / `event_bus.py`：`yaanl.trace/v1` 录制器、`D0` 路径重放与不可变分叉热介入（自动作废下游旧 `kv_cache_ref`），以及原语事件总线 + `jlog-yaanl` 分级日志外挂示例。
- **量化验收标准**：
  - **场景 4** `atomic` 异常中断时全部 `AtomicRollback` 容器 `100%` 回滚并确定触发 `SemanticMemory` 的 `on_abort` 补偿；
  - **场景 5** `seam` 介入派生不可变新分支并失效旧缓存；`jlog-yaanl` 动态切换日志分级且零侵入核心业务代码。

### 里程碑 `M4`：`prototype/interface/` —— 工程交接闸门、I/O 录放桩与人机闭环演示
- **交付物**：
  - `handoff_gate.py`：`yaanl.handoff/v1` 交接闸门校验器（接入 `prototype/core/`）与强制 `alignment_provenance` 注入。
  - `io_stub.py`：强制出站 Record-and-Replay `ToolRef` 录放桩（重放默认走录制快照，零重复外部副作用）。
  - `debug_loop.py`：`yaanl.debug_feedback/v1` 双路径演示（路径 A 运行态热纠偏 / 路径 B `Spec` 演进回流）与不可满足契约的 `ESCALATE_TO_ALIGNMENT` 熔断演示。
- **量化验收标准**：
  - 非法交接包在 `handoff_gate` `100%` 拦截；`replay` 默认触发 `0` 次真实外部调用；不可满足 `Spec` 在 $K$ 步内确定触发 `ESCALATE_TO_ALIGNMENT`。
