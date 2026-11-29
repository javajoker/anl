# RFC-0003：混合 AOT 编译器、正交载体原语与确定性下沉编译

- **RFC 编号**：`RFC-0003`
- **状态**：`ACCEPTED`（已决议通过）
- **版本**：`1.0`
- **权威版本**：英文版 [`docs/rfcs/RFC-0003-hybrid-aot-compiler-carriers.md`](../../rfcs/RFC-0003-hybrid-aot-compiler-carriers.md)（如存在语义分歧，以英文版为准）
- **前置依赖**：[`RFC-0001`](./RFC-0001-ai-native-cognitive-paradigm.md)、[`RFC-0002`](./RFC-0002-core-grammar-type-system-ir.md)、[需求基线决议 v1.0](../01-requirements-baseline-v1.0.md)
- **覆盖需求**：`T1`、`T2`、`T3`，以及编译器层对 `C4`、`A9`、`A10` 的工程落地
- **决议日期**：`2026-11-29`

---

## 1. 架构核心原则：底层元能力完备，上层组合与内控彻底解耦

严格贯彻[需求基线决议 v1.0](../01-requirements-baseline-v1.0.md)确立的四层解耦模型（`语言本体 / 编译与运行时 / 标准库与业务工程套件 / 外围接口工具链`），层 2（编译器与运行时）**绝不写死特定的业务载体拓扑、日志业务分级或发布审批流程**。

层 2 仅提供**最小化、正交、可形式化验证的编译与运行元原语**：
- **层 2（编译器与运行时）负责**：静态纯度切分、借助成熟编译生态的确定性机器码下沉、单载体统一构建与调用 ABI、硬件级确定性原语、双轴版本清单锁定，以及中立的重编译/程序转写基础工具。
- **层 3（标准库与业务套件）+ AI 程序员 / AI 项目经理负责**：按业务场景自由组合多载体拓扑（覆盖链、主副校验级联、多路共识、灰度对比等）、实测调试并拍板最终上线方案、外挂可插拔业务可观测/日志分级工具（类比 `jlog` / `slf4j`），以及制定工程内控与发布治理流程。

---

## 2. 端到端混合 AOT 编译流水线

```text
yaanl.ir/v1 (规范 IR + Spec + @ai-hint)
   │
   ├── [Pass 1: 静态验证与纯度切分]
   │     - 执行 RFC-0002 全量检查（SSA、类型、精化约束、计算域格、SMT 契约验证）
   │     - 将依赖图静态划分为 Tier A（纯符号）、Tier B（封闭域载体）、Tier C（开放模型）
   │
   ├── [Pass 2: 复用成熟编译生态的确定性下沉]
   │     - 将纯符号 SSA、代数类型、穷尽 match、确定性清理与载体胶水下沉至 Rust / LLVM IR / WASM
   │     - 纯 Tier A 程序到此结束 ──> 独立原生机器码或 WASM 可执行文件，零 AI 运行时依赖
   │
   ├── [Pass 3: 可插拔物理载体构建与绑定]
   │     - 将各 CarrierRef<In, Out> 绑定至对应物理载体实现：
   │       （L1 硬编码 | L2 KG/RAG | L3 微调子矩阵/蒸馏子模型 | L4 基座模型）
   │     - 构建模式: dev（快速代理）| hotfix（复用冻结 L3，仅编 L1/L2）| release（全量构建）
   │
   ├── [Pass 4: 保真度与规范验证闸门]
   │     - 对照锁定 Spec 契约与验证基准集验收装配产物，签发机器可读验证证书
   │
   └── [Pass 5: 双轴版本打包（.yaanlb 产物包）]
         - 锁定程序轴（unit_id、spec_hash、logical_hash）
         - 锁定目标与载体轴（目标环境指纹 + 各物理载体哈希）
```

---

## 3. 确定性下沉策略：复用成熟编译语言生态（`T1`）

不从零重复造轮子开发底层优化器、寄存器分配器与多架构代码生成器，YAANL 的确定性下沉后端直接对接**已有工业级成熟编译语言与 IR 生态**：

- **首选原生下沉路径**：`yaanl.ir/v1`（确定性 SSA） → **Rust**（或直出 **LLVM IR**） → **原生机器码（x86_64 / ARM64）** 及 **WASM32**。
- **结构天然同构优势**：
  - YAANL 不可变 SSA 绑定（`n1: T = ...`）与 Rust 不可变 `let` 绑定 1-to-1 映射；
  - YAANL 封闭 `record`、标签联合 `sum`、`Option<T>` 与穷尽 `match` 与 Rust `struct`、`enum`、`Option<T>` 及编译期穷尽 `match` 1-to-1 映射；
  - YAANL 确定性清理（`finally`）平滑映射为作用域 RAII（`Drop`）守卫；
  - 直接免费继承数十年沉淀的 LLVM 激进优化、低能耗原生执行、内存安全、跨架构编译与原生 FFI 能力。
- **Tier A 退化保证**：任何静态判定为 `tier A`（`domain pure` 且零 `carrier` 依赖）的 YAANL 模块或程序，经此路径直接产出独立传统机器码或 WASM 二进制，**外部 AI 运行时依赖为 `0`**。

---

## 4. 正交载体 ABI 与可自由组合的多载体拓扑（`T1`）

### 4.1 单载体统一三态调用 ABI（层 2 元原语）
无论物理载体是硬编码机器逻辑、KG/RAG 索引、LoRA 微调子矩阵、独立蒸馏子模型还是基座大模型，均实现同一强类型三态协议：

```text
CarrierResult<Out> = Sum [
  | Hit(value: Out, confidence: Float64, frame: StateFrame<Out>, provenance: CarrierProv)
  | Miss(reason: Text, provenance: CarrierProv)
  | Reject(code: Text, detail: Text, provenance: CarrierProv)
]
```

- **`Hit`**：本载体明确命中并输出结论；
- **`Miss`**：当前输入不在本载体显式覆盖/补丁范围内，调用方可透传或路由至其他载体；
- **`Reject`**：显式命中硬阻断/否定规则，立刻中止透传并在未捕获时触发功能性异常（`CarrierFailure` / `ContractViolation`）。

### 4.2 确定性覆盖优先级原语（层 2 安全保证）
当多类载体作为显式版本覆盖叠加生效（如大版本蒸馏权重 + 小版本 KG/硬编码热更新）时，层 2 提供严格确定的短路优先级规则：

```text
L1 显式硬编码逻辑  >  L2 外部 KG / 规则补丁  >  L3 微调子矩阵 / 蒸馏子模型  >  L4 基座大模型
```

任意高优先级载体返回 `Hit` 或 `Reject` 时立即短路，彻底防止大版本旧权重静默压过小版本显式补丁。

### 4.3 面向业务的自由组合拓扑（层 3 套件 + AI 程序员编码调试拍板）
鉴于真实业务场景高度多样，多载体组合拓扑**不由编译器写死**，而是由 **AI 程序员基于 YAANL 元原语与层 3 标准套件自由组合、压测调试，并以实测结果拍板最终上线方案**：
- **覆盖链（`OverlayChain`）**：基于 `Hit`/`Miss`/`Reject` 实现 L1 → L2 → L3 → L4 确定性短路覆盖；
- **主副校验级联（`VerifyCascade`）**：L3 低能耗子模型主力执行 + 低置信度或抽检条件下路由 L4 主模型/符号校验器复核；
- **多路共识（`ConsensusVote`）**：多载体并行执行并结合确定性聚合断言；
- **影子/灰度对比（`ShadowCompare`）**：新旧载体并行运行并采集偏移指标；
- **调试定版闭环**：AI 程序员在 `dev`/预发环境对比不同组合的延迟、能耗与保真度，最终锁定最优组合打包上线。

---

## 5. 双轴产物清单、原始确定性分级与业务工具分级解耦（`T2`、`A9`）

### 5.1 双轴版本清单（`yaanl.bundle/v1`）
```json
{
  "bundle_version": "yaanl.bundle/v1",
  "build_mode": "dev | hotfix | release",
  "program_axis": {
    "unit_id": "risk.assess_order@1.0.0",
    "spec_hash": "sha256:<不可变规范哈希>",
    "logical_hash": "sha256:<剔除注释后的规范IR哈希>"
  },
  "target_axis": {
    "target_fingerprint": "sha256:<目标环境综合指纹>",
    "native_target": "x86_64-native | aarch64-native | wasm32",
    "base_model_weight_hash": "sha256:<基座权重哈希或none>",
    "inference_engine": {
      "name": "vllm | llama.cpp | native",
      "version": "...",
      "core_determinism_grade": "D0 | D1 | D2",
      "kernel_flags": ["deterministic_reduction", "fixed_batch_invariance"]
    },
    "carriers": [
      { "ref": "risk.rule_patch", "layer": "L1_HARDCODE", "hash": "sha256:..." },
      { "ref": "risk.kg_hotfix", "layer": "L2_KG_OVERLAY", "version": "1.0.3", "hash": "sha256:..." },
      { "ref": "risk.model_v2", "layer": "L3_SUBMATRIX", "version": "1.0.0", "hash": "sha256:..." }
    ]
  },
  "verification_certificate": {
    "spec_smt_verified": true,
    "fidelity_score": 0.992,
    "fidelity_threshold": 0.98
  }
}
```

### 5.2 原始语言/运行时分级 vs. 业务工具分级
严格区分底层硬件/运行时原始能力分级与外挂业务套件分级：

1. **原始运行时确定性分级（层 2 元能力，由 AI 程序员按单元/环境自主选级）**：
   - **`D0`（比特精确张量重放）**：启用确定性算子归约 + 批无关调度 + 固定种子，保证浮点矩阵与 KV-Cache 逐比特复现（启用 `A9` 精确张量路径 Debug 时必选）。
   - **`D1`（输出一致）**：同种子与贪心解码保证结构化/Token 输出一致，允许更高吞吐硬件核。
   - **`D2`（有界随机采样）**：显式用于 `infer.sample(...)` 探索/采样节点。
2. **业务观测、日志与审计分级（层 3 外挂可插拔工具，类比 `jlog` / `slf4j`）**：
   - 基于语言本体的 `seam`、`StateFrame` 与事件追踪元特性（`A9`、`T4`）构建。
   - 业务日志级别、审计抽检比例、可选语义投影工具及告警策略均由 AI 程序员外挂配置，独立于编译器内核演进。

---

## 6. 构建模式、跨代重编译与内控外置的转写工具（`T3`、`C4`、`A10`）

### 6.1 三种成本平衡构建模式
- **`dev`**：零重型蒸馏，快速绑定本地硬编码/KG 与母模型代理，支撑高频迭代；
- **`hotfix`**：复用冻结大版本 L3 蒸馏/微调权重，秒级增量重编 L1 硬编码或 L2 KG 补丁；
- **`release`**：全量构建（含按需大版本子矩阵微调/蒸馏）、保真度闸门验收及双轴证书签发。

### 6.2 中立的重编译与语义等价转写工具
当开源权重或 LLM 推理框架更新时，层 2 提供两项**中立的 CLI/API 基础能力**：
1. **`yaanl recompile`**：保持 `Spec` 与 `Impl` 不变，面向新目标环境指纹重新下沉并装配载体；
2. **`yaanl rewrite`**：锁定 `spec_hash`（`C4`），面向新模型能力画像合成候选实现 `Impl'`（`A10`），强制校验：
   - `spec_hash` 比特一致性 = `100%`；
   - `RFC-0002` 静态类型、计算域、纯度与 SMT 检验通过率 = `100%`；
   - 行为回归基准集等价通过率 $\ge \tau_{\text{equiv}}$。

### 6.3 工程流程与发布内控外置
`yaanl recompile` 与 `yaanl rewrite` 仅产出包含候选产物包、结构化 Diff、验证证书与回归报告的标准化结果。**具体审批流、灰度放量、自动合入或人工签核等工程内控策略不写死在编译器中**，完全交由 **AI 程序员或 AI 项目经理内控工具链** 自主决策与编排。
