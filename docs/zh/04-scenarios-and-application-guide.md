# YAANL 典型场景与应用参考指南

- **文档状态**：`REFERENCE GUIDE（非规范参考文档）`
- **版本**：`1.0`
- **权威版本**：英文版 [`docs/en/04-scenarios-and-application-guide.md`](../en/04-scenarios-and-application-guide.md)（如存在语义分歧，以英文版为准）

> **说明**：本文档独立于 `docs/rfcs/` 之外，系统汇总 `RFC-0001`–`RFC-0006` 讨论与设计过程中沉淀的典型业务场景、完整 `.yaanl` 代码示例、工程类比与端到端工作流，作为**阶段 5（执行计划）**与**阶段 6（原型实现）**的自包含参考手册，无需依赖历史聊天记录即可独立开展工程落地。

---

## 1. 分层生态心智模型（工程类比速查）

| YAANL 架构层 | 传统软件生态类比 | 核心职责 | 规范锚点 |
| :--- | :--- | :--- | :--- |
| **层 1：语言本体** | Java 语言规范 | 极简零歧义形式文法、SSA 数据流、精化类型、`infer`、`seam`、`try/catch/finally`、`atomic`、`par ... join`、`@ai-hint`/`@doc` | `RFC-0001`、`RFC-0002 v1.2` |
| **层 2：编译器与运行时** | `javac` + `JVM` | 静态验证器、Rust/LLVM/WASM 下沉编译、`Hit/Miss/Reject` 载体 ABI、`D0/D1/D2` 确定性原语、`yaanl.bundle/v1`、`yaanl.trace/v1`、原语事件总线 | `RFC-0003`、`RFC-0004` |
| **层 3：标准库与业务套件** | `JDK` + `Spring Boot` + `jlog` + `Maven/Cargo` | 开放四维 Trait 记忆容器（`ExactStore`/`WorkingBuffer`/`TraceLog`/`SemanticMemory`/`LatentMemory`）、载体组合器（`OverlayChain`/`VerifyCascade`/`ConsensusVote`）、Saga、沙箱、`.yaanlp` 业务包 | `RFC-0004`、`RFC-0006` |
| **层 4：外围接口工具链** | API 网关 + 需求对齐平台 | 自然语言认知对齐（可独立用前沿大模型）、MCP/REST/遗留二进制 `ToolRef` 桥接、I/O 录放桩、人类 Debug 多模态介入闭环 | `RFC-0005` |

---

## 2. 八大典型端到端应用场景

### 场景 1：纯符号 Tier A 规则/计价引擎（完全退化为传统机器码）
- **业务场景**：确定性定价、税费计算、合规硬规则或路由判断，完全不涉及概率推理。
- **运行机制**：
  - 声明为 `domain pure tier A`，前置 SMT 可判定 `Spec` 契约，主体采用不可变单操作 SSA。
  - Pass 1 通过 SMT 数学证明后置契约 `c_post_vip` 恒成立。
  - Pass 2 下沉至 **Rust → 原生机器码 / WASM32**（`RFC-0003`）。
- **结果**：产出独立机器码二进制，**外部 AI 运行时依赖 = `0`**、零推理能耗、100% 形式化验证。
- **原型锚点**：`prototype/core/` + `prototype/compiler/` 首个端到端垂直切片验证用例。

```yaanl
unit "pricing.calc_discount@1.0.0"
domain pure tier A

spec {
  in  amount : Float64 where (amount > 0.0);
  in  is_vip : Bool;
  out final  : Float64 where (final > 0.0 && final <= amount);
  post c_post_vip : (is_vip == true => final <= amount * 0.9);
}

@ai-hint {
  lowering_note: "pure arithmetic tier A; eligible for direct Rust/WASM native codegen";
}

impl {
  n1: Float64 = mul(amount, 0.9);
  n2: Float64 = match (is_vip) {
    true  => n1;
    false => amount;
  };
  return n2;
}

@doc "确定性 VIP 九折计价单元：静态可证输出恒正且不超过输入原价。"
```

---

### 场景 2：大小版本混合装配的企业风控引擎（多载体 + 异常兜底）
- **业务场景**：高并发订单风控，要求生产执行极低能耗、同时支持当日高频业务规则热更新。
- **运行机制**：
  - **大版本发布（`v1.0.0`，`yaanl build --mode release`）**：将领域知识与时序工作流蒸馏/微调为紧凑的 **L3 LoRA 子矩阵或独立蒸馏子模型**，搭配编译后的确定性机器码骨架。
  - **小版本热修（`v1.0.1`，`yaanl build --mode hotfix`）**：复用冻结的 L3 权重，秒级增量发布 **L1 硬编码规则补丁** 或 **L2 KG 知识补丁**。
  - **运行期编排**：AI 程序员基于层 3 组合套件装配 `OverlayChain`（`L1 > L2 > L3 > L4` 按 `Hit/Miss/Reject` 短路），并按需叠加 `VerifyCascade` 将灰区置信度样本路由至 L4 主模型复核。
  - **幻觉异常处理**：输出越界立即抛出 `HallucinationDrift`，由 `try / catch / finally` 确定性兜底为 `Action.Hold` 并落盘审计轨迹与外挂 `jlog`。

```yaanl
unit "risk.assess_order@1.0.0"
domain stochastic tier B

deps {
  unit "risk.rule_score@1.0.0" : pure (Order) -> Score;
  pkg  "yaanl.std/jlog@1.2.0::emit" : effect (AuditEntry) -> Unit;
  carrier "risk.model_v2"      : CarrierRef<OrderFeat, RiskOut>;
  mem "audit_trace"            : MemHandle<TraceLog, AuditEntry>;
}

types {
  record Order        { id: Text, amount: Float64, currency: Text };
  record Score        { value: Float64 };
  record OrderFeat    { order: Order, base: Score };
  sum    Action       [ Approve | Hold | ManualReview ];
  record RiskOut      { score: Float64, suggested_action: Action };
  record RiskDecision { score: Float64, action: Action };
  record AuditEntry   { id: Text };
}

spec {
  in  order : Order where (order.amount > 0.0);
  in  seed  : Int64;
  out res   : RiskDecision where (res.score >= 0.0 && res.score <= 1.0);

  pre  c_pre_1  : (order.currency != "");
  post c_post_1 : (res.score >= 0.8 => res.action == Action.Hold);
  raises [ HallucinationDrift, CarrierFailure, BoundExceeded ];
}

@ai-hint {
  carrier_strategy: "major release via L3 LoRA sub-matrix; hotfix rules via L1/L2 overlay";
  verify_cascade:   "route L3 scores in [0.65, 0.80] to L4 base verifier in Layer 3 suite";
}

impl {
  n1: Score     = call "risk.rule_score@1.0.0"(order);
  n2: OrderFeat = record.OrderFeat { order: order, base: n1 };

  n3: RiskDecision = try {
    n4: StateFrame<RiskOut> = infer.seeded(
      carrier: "risk.model_v2",
      input:   n2,
      seed:    seed
    );
    n5: StateFrame<RiskOut> = seam "s_review_1"(n4, mode: AuditHook);
    n6: RiskOut             = frame.value(n5);
    n7: Float64             = field(n6, score);

    assert c_hal_1 : (n7 >= 0.0 && n7 <= 1.0)
      else raise HallucinationDrift("score_out_of_range");

    n8: Bool   = ge(n7, 0.8);
    n9: Action = field(n6, suggested_action);
    n10: Action = match (n8) {
      true  => Action.Hold;
      false => n9;
    };
    n11: RiskDecision = record.RiskDecision { score: n7, action: n10 };
    return n11;
  } catch (e: HallucinationDrift | CarrierFailure) {
    n12: RiskDecision = record.RiskDecision { score: 1.0, action: Action.Hold };
    return n12;
  } finally {
    n13: Text       = field(order, id);
    n14: AuditEntry = record.AuditEntry { id: n13 };
    n15: Unit       = mem.append("audit_trace", n14);
    n16: Unit       = call "yaanl.std/jlog@1.2.0::emit"(n14);
  };

  return n3;
}

@doc "订单风险评估单元：融合确定性规则评分与定种概率载体；遇幻觉偏移确定性兜底为 Hold，并写入不可变审计轨迹与分级日志。"
```

---

### 场景 3：AI-Native 程序员高频微迭代与工具链自驱闭环
- **业务场景**：AI-Native 程序员通过层 4B 暴露的 MCP / JSON-RPC 工具链控制面（`RFC-0005`）自主完成新单元开发、校验与收敛。
- **运行机制**：
  1. 从 `yaanl.handoff/v1` 交接闸门接收已锁定的 `Spec`（及可选前置 `@ai-hint`）；
  2. 仅加载第三方 `.yaanlp` 包的极简 `stubs/`（纯 `Spec` 存根），杜绝上下文窗口膨胀（`RFC-0006`）；
  3. 在 CFG 约束解码下 `100%` 语法零错误生成 `Impl`；
  4. 调用 `yaanl verify`：若 `c_post_1` 未通过证明，直接获取最小 `yaanl.diag/v1` 反例诊断包（如 `culprit_nodes: ["n10"]`），定点重写单个节点；
  5. **防死循环熔断**：若 `Spec` 不可满足（`E_SPEC_UNSAT`）或连续 $K$ 次修复震荡不收敛，自动熔断并抛出 `ESCALATE_TO_ALIGNMENT` 回流子层 4A 修正业务需求。

---

### 场景 4：混合记忆容器与跨容器原子事务安全
- **业务场景**：单步业务需同时更新账户精确状态（`ExactStore`）、写入合规日志（`TraceLog`）、压入受 $L_{\text{eff}}(M)$ 约束的推理工作区（`WorkingBuffer`）并同步写入外置向量库（`SemanticMemory`）。
- **运行机制**：
  - 使用 `atomic("acct_store", "work_buf", "audit_log", "vec_mem") { ... } on_abort (e) { ... }`（`RFC-0002 v1.2`、`RFC-0004`）；
  - 静态检查器检测到 `vec_mem` 的原子性轴为 `Compensable`，编译期强制要求编写 `on_abort (e)` 补偿逻辑；
  - 若 `work_buf` 越过 $L_{\text{eff}}(M)$ 触发 `BoundExceeded`，运行时在单一逻辑时钟下对前三个本地可回滚容器执行 `100%` 原子回滚，并执行 `on_abort` 补偿外置向量库；
  - **未来演进兼容**：未来接入新型持久 KV 池或快权重 `LatentMemory` 时，只需以 `.yaanlp` 包声明其四维能力契约，语言文法零改动。

---

### 场景 5：多步推理浮点路径 Debug 重放与人类多模态介入
- **业务场景**：多步子模型流水线在线上产出意外业务决策，需要 AI 调试员精确复现，并允许人类业务专家随时介入纠偏或触发版本迭代。
- **运行机制**：
  1. **AI 原生精确路径重放**：AI 调试员在 `D0` 确定性等级下执行 `yaanl replay --trace tr_01 --stop-at s_step_2`，严格沿原始浮点矩阵与 KV-Cache 路径（`tensor_path_ref`、`kv_cache_ref`）逐帧复现（无需人类可读开销），同时外部 MCP/API 调用默认走录制 I/O 桩（零重复副作用，`RFC-0005`）；
  2. **按需人类查看**：若需人类审核，由调试员显式调用外挂投影工具 `tool.project(frame, "human.markdown_v1")`；
  3. **人类多模态介入双路径**（如人类以自然语言 + 新政策截图给出纠偏）：
     - **路径 A（单次运行态热纠偏）**：子层 4A 将人类意图转为强类型状态补丁经 `yaanl.handoff/v1` 校验注入 `s_step_2` → 失效下游旧 KV-Cache、派生不可变新轨迹分支（`parent_branch = tr_01`）并恢复完成本次运行；
     - **路径 B（需求逼近与永久迭代）**：封装 `yaanl.debug_feedback/v1` 回流子层 4A 更新 `Spec` 与测试用例 → 驱动 AI 程序员迭代 `Impl` 并走 `hotfix`/`release` 重编 → 用原始失败轨迹 `tr_01` 重放验证修复。

---

### 场景 6：业务包生态（`jlog-yaanl`）、显存懒加载与结构化并发共识
- **业务场景**：生产项目同时接入分级日志包 `jlog-yaanl` 与两个领域 LoRA 载体包（`fraud-pack`、`credit-pack`），并发调用双载体做低延迟共识决策。
- **运行机制**：
  - `yaanl.lock` 双轴锁死程序轴哈希与目标轴（`base_model_weight_hash` + `wasm32`/`native`）变体（`RFC-0006`）；
  - `jlog-yaanl` 订阅层 2 原语事件总线（`RFC-0004`），AI 程序员按业务动态调整日志分级而不侵入核心逻辑；
  - 针对重型 LoRA 载体配置 `on_demand_swap(vram_budget_mb: 4096, eviction: LRU)`，在显存预算内动态热插拔且绝不影响 `D0`/`D1` 数值与轨迹输出；
  - 使用 `par { b1: ...; b2: ...; } join (b1, b2) => ...` 并发推理：底层由 Rust/WASM 协程或 GPU 批推理并行加速，`join` 严格按源码词法序（`b1` → `b2`）确定性归约，共享记忆操作经 `logical_seq` 全序录制，保住 `100%` 并发可重放性。

---

### 场景 7：基座模型换代或推理框架升级（重编译与语义等价转写）
- **业务场景**：开源基座模型由 `OpenModel-v2` 升级至 `OpenModel-v3`，或底层推理引擎切换至新版内核。
- **运行机制**：
  - **按需重编译（`yaanl recompile`）**：源码不变，重新装配载体并签发新 Target Axis 指纹；若某第三方 `.yaanlp` 缺失 `OpenModel-v3` 匹配权重，默认 `FAIL_BUILD` 防止静默乱码，显式配置后方可触发 `REBUILD_FROM_IR` 或 `FALLBACK_EXPLICIT`（`RFC-0006`）；
  - **语义等价转写（`yaanl rewrite`）**：锁死 `spec_hash`（100% 一致），合成适配新模型能力的新实现 `Impl'`（`A10`），经静态/SMT 验证 + 行为回归等价验证（$\ge \tau_{\text{equiv}}$）后产出候选包与验证证书，交由 AI 项目经理内控工具链决定灰度放量或签核发布（`RFC-0003`）。

---

### 场景 8：遗留软件与现有 MCP 生态集成
- **业务场景**：在已有 Java/C++ 遗留二进制、REST 微服务与 MCP Tool 生态的企业环境中渐进引入 YAANL。
- **运行机制**：
  - **即刻互通（黑盒封装）**：由 OpenAPI/Protobuf/MCP Schema 或 WIT 自动生成强类型 `ToolRef<In, Out>` 存根，并统一加装强制 I/O 录放桩（`RFC-0005`）；编译后的 `.yaanlb` 产物同步对外自动暴露为 MCP Server Tool 或 Rust/C FFI 库；
  - **渐进重构（白盒绞杀者模式）**：子层 4A 从遗留源码提取形式化 `Spec` 与行为回归集，经 `yaanl.handoff/v1` 交由 AI-Native 程序员分模块重写为可验证的原生 YAANL 单元。

---

## 3. 执行计划与原型实现自包含阅读清单

在全新会话中直接开展 **阶段 5（执行计划）** 与 **阶段 6（原型实现）** 时，只需按顺序查阅仓库内以下文档，无需回顾任何聊天记录：

1. **流程与治理**：[`00-governance-and-process.md`](./00-governance-and-process.md)
2. **需求基线与量化指标**：[`01-requirements-baseline-v1.0.md`](./01-requirements-baseline-v1.0.md)
3. **双语精确术语表**：[`02-glossary-and-terminology.md`](./02-glossary-and-terminology.md)
4. **顶层架构与路线图**：[`03-architecture-and-prototype-roadmap.md`](./03-architecture-and-prototype-roadmap.md)
5. **全套已决议设计 RFC**：[`RFC-0001`](./rfcs/RFC-0001-ai-native-cognitive-paradigm.md) → [`RFC-0002 (v1.2)`](./rfcs/RFC-0002-core-grammar-type-system-ir.md) → [`RFC-0003`](./rfcs/RFC-0003-hybrid-aot-compiler-carriers.md) → [`RFC-0004`](./rfcs/RFC-0004-memory-contracts-trace-provenance.md) → [`RFC-0005`](./rfcs/RFC-0005-interface-toolchain-handoff.md) → [`RFC-0006`](./rfcs/RFC-0006-package-ecosystem-concurrency.md)
6. **建议的首个端到端原型垂直切片**：
   - **`prototype/core/`（Python）**：实现 `RFC-0002 v1.2` 词法/LL(1) 解析器、`.yaanl ↔ yaanl.ir/v1` 双向无损互转、剥离注释的 `logical_hash`、静态 SSA/类型/域/纯度检查器及 `yaanl.diag/v1` 输出，以 **场景 1** 和 **场景 2** 作为黄金测试集；
   - **`prototype/compiler/`（Python → Rust）**：将 **场景 1**（Tier A 纯符号单元）由 `yaanl.ir/v1` 下沉生成独立 Rust 源码并经 `rustc` 编译运行，同时产出 `yaanl.bundle/v1` 双轴清单；
   - **`prototype/stdlib/`**：实现内存版 `ExactStore`、`WorkingBuffer`（含 $L_{\text{eff}}$ 越界拦截）、`TraceLog`、`atomic(...)` 暂存回滚、`yaanl.trace/v1` 与原语事件总线，以 **场景 4** 和 **场景 5** 为验收用例；
   - **`prototype/interface/`**：实现 `yaanl.handoff/v1` 交接闸门校验器与带录放桩的 `ToolRef` 桥接，以 **场景 8** 为验收用例。
