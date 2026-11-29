# RFC-0006：`.yaanlp` 业务包生态、双轴依赖仓库与结构化确定性并发

- **RFC 编号**：`RFC-0006`
- **状态**：`ACCEPTED`（已决议通过）
- **版本**：`1.0`
- **权威版本**：英文版 [`docs/rfcs/RFC-0006-package-ecosystem-concurrency.md`](../../rfcs/RFC-0006-package-ecosystem-concurrency.md)（如存在语义分歧，以英文版为准）
- **前置依赖**：[`RFC-0001`](./RFC-0001-ai-native-cognitive-paradigm.md)、[`RFC-0002 (v1.2)`](./RFC-0002-core-grammar-type-system-ir.md)、[`RFC-0003`](./RFC-0003-hybrid-aot-compiler-carriers.md)、[`RFC-0004`](./RFC-0004-memory-contracts-trace-provenance.md)、[`RFC-0005`](./RFC-0005-interface-toolchain-handoff.md)
- **覆盖需求**：`E2`（业务工程套件生态）、`T1`/`T2`/`T3`（双轴依赖解析与显存载体生命周期）、`A2`/`A9`（上下文防膨胀与并发确定性重放）
- **决议日期**：`2026-11-29`

---

## 1. 三态业务工具包规范（`.yaanlp`）

YAANL 业务工程套件、外挂可观测插件（如 `jlog-yaanl`）、Saga 补偿框架、自定义记忆容器（`RFC-0004`）及领域知识/微调载体包统一以**三态混合包（`.yaanlp`，`yaanl.pkg/v1`）**形态发布与引用：

```text
jlog-yaanl@1.2.0.yaanlp
├── yaanl.pkg.json      # 签名清单：包名、SemVer、不可伪造的 domain/tier 导出签名、
│                     # 模型兼容矩阵、显存载体加载策略、原语事件总线订阅声明
├── stubs/            # 极简 Spec-Only 接口存根（仅含 Spec + @ai-hint），防 AI 上下文膨胀
├── ir/               # 规范 IR 单元（yaanl.ir/v1），参与跨包静态验证、内联优化与 T3 转写
├── native/           # 可选原生插件（默认 ABI：WASM Component Model / WIT；高性能可选 Rust/C FFI）
└── carriers/         # 可选预构建 L2 KG 快照或按 base_model_weight_hash 分桶的 L3 LoRA/蒸馏子模型变体
```

### 核心完整性与 AI-Native 保障
1. **不可伪造的纯度/计算域签名**：包构建时编译器对每个导出符号的 `(domain, tier, spec_hash)` 签名写入清单；`pure` Tier A 单元若试图引用外部包的 `effect` 或 `stochastic` 导出符号，Pass 1 静态检查直接拦截（`E_DOMAIN_VIOLATION`），防止隐蔽成本与幻觉传染。
2. **零上下文窗口膨胀**：AI-Native 程序员引用外部包时仅加载极轻量的 `stubs/`（纯 `Spec` 签名与 `@ai-hint`），绝不将第三方包的完整 `Impl` 塞进上下文窗口。
3. **跨包编译融合**：
   - 包内 `ir/` 单元参与全程序 SSA 下沉（Rust/LLVM/WASM）、跨包死代码消除与内联（`RFC-0003`）；
   - 包内 `native/` 插件默认通过 **WASM Component Model (WIT)** 跨平台沙箱绑定，高性能路径显式开放 Rust/C FFI；
   - 包内 `carriers/` 直接并入项目 `yaanl.bundle/v1` 双轴清单；
   - 横切治理包（如 `jlog-yaanl`）通过订阅层 2 原语事件总线（`RFC-0004` 第 6 节）零侵入介入业务运行。

---

## 2. 双轴依赖解析与 `yaanl.lock` 锁文件

项目依赖通过 **`yaanl.lock`（`yaanl.lock/v1`）** 沿**双轴**锁定：

1. **程序逻辑轴**：锁定所有直接与传递依赖包的 `(pkg_id, semver, spec_hash, logical_hash)`。因 YAANL 单元 ID 原生携带精确版本号（`"pkg/foo@1.2.0"`），**同进程天然支持同一包多版本共存**，根除菱形依赖冲突。
2. **目标与载体轴**：锁定匹配的原生目标平台（`wasm32` / `x86_64-native` / `aarch64-native`）及匹配当前项目 `base_model_weight_hash` 的物理载体变体哈希。

### 模型-载体矩阵失配策略（杜绝静默乱码）
当依赖包预构建的 L3 LoRA/子矩阵基于 `BaseModel A` 训练，而当前项目针对 `BaseModel B` 编译时，解析器按显式项目策略处理：

| 策略 | 行为 | 默认状态 |
| :--- | :--- | :--- |
| **`FAIL_BUILD`** | 编译期直接失败并输出结构化兼容诊断（`E_MODEL_MATRIX_MISMATCH`） | **默认安全策略** |
| **`MATCH_EXACT`** | 优先从仓库拉取匹配 `BaseModel B` 的预构建变体 | 始终优先尝试 |
| **`REBUILD_FROM_IR`** | 若 `.yaanlp` 含 `ir/` + `Spec` + 校准集，自动触发 `T3` 本地重编/适配 `BaseModel B` | 需显式授权开启 |
| **`FALLBACK_EXPLICIT`** | 显式降级至 L2 KG 或 L4 基座模式，输出编译期告警并记入 `yaanl.bundle/v1` 血缘 | 需显式授权开启 |

---

## 3. 重型载体生命周期与显存懒加载（VRAM Lazy Mount）

普通代码与对象的懒初始化直接交由下沉的 Rust/WASM 宿主运行时（`OnceLock`、WASM 组件延迟实例化）解决。针对动辄数百 MB 至数 GB 的 AI 重型载体（LoRA 子矩阵、蒸馏子模型、大型 KG 索引），`yaanl.pkg.json` 与部署配置提供显式**载体加载策略**：

- **`eager`**：进程启动时预驻显存/内存（服务低延迟核心路径）；
- **`lazy`**：首次调用对应 `CarrierRef` 时挂载并常驻；
- **`on_demand_swap(vram_budget_mb, eviction: LRU | Priority)`**：在显存预算硬上限内动态热换入/换出 LoRA 或子模型。

**确定性不变量**：载体在显存中的换入/换出仅允许影响冷加载延迟，**绝不允许改变 `target_fingerprint` 及 `D0`/`D1` 模式下的数值输出与逻辑轨迹**。

---

## 4. 结构化确定性并发与可重放调度

### 4.1 严禁在语言本体暴露裸线程锁
原始 OS 线程、裸 `Mutex`/`RWLock` 与手工加解锁原语**明确排除在 YAANL 语言本体之外**，从根源避免 AI 程序员写出死锁与数据竞争。底层线程池、协程调度器与锁原语安全封装在下沉的 Rust/WASM 宿主运行时与层 3 标准库中。

### 4.2 结构化 Fork-Join 并行原语（`par ... join`，同步至 `RFC-0002 v1.2`）
```yaanl
n_joined: JoinedOut = par {
  b1: ScoreA = call "risk.sub_a@1.0.0"(order);
  b2: ScoreB = call "risk.sub_b@1.0.0"(order);
} join (b1, b2) => record.JoinedOut { a: b1, b: b2 };
```

- **无共享只读输入**：并发分支仅可读取外层不可变 SSA 绑定（结构性零数据竞争），底层由宿主运行时以多线程、协程或 GPU 批推理并发执行；
- **词法序确定性归约**：无论各分支物理完成先后，`join` 合并输出与子轨迹提交严格按**源码词法声明顺序（`b1` → `b2` …）**执行；
- **确定性取消与清理**：任一分支抛出未捕获功能性异常时，确定性取消兄弟分支并触发全部 `finally` / `atomic` 回滚清理。

### 4.3 共享记忆并发访问的确定性重放
- 并发分支访问共享 `MemHandle` 容器（`ExactStore`、`TraceLog`、`atomic(...)`）时，层 2 运行时通过单调**逻辑时钟（`logical_seq`）**串行定序，并将完整全序原样录制进 `yaanl.trace/v1`；
- `yaanl replay` 严格按已录制的 `logical_seq` 交错顺序复现并发调度，即使在多载体/多智能体并发场景下依然保证 **`100%` 确定性重放（`T2`、`A9`）**。
