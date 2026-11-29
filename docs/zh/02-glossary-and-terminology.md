# 权威双语精确术语表

- **文档状态**：`BASELINE`
- **版本**：`1.1` *（依据 `RFC-0001`–`RFC-0006` 全量同步增补）*
- **权威版本**：英文版 [`docs/en/02-glossary-and-terminology.md`](../en/02-glossary-and-terminology.md)（如存在语义分歧，以英文版为准）

> **目的**：在中文宽语义讨论与英文精确工程规范之间建立一一对应的术语锚点，彻底避免“宏观语义对齐、具体术语漂移”的工程隐患。

---

| 权威英文术语 | 中文术语 | 精确定义 | 明确不是（反义澄清） |
| :--- | :--- | :--- | :--- |
| **YAANL Language Core** | AI 原生语言本体 | 最小化且无歧义的语言核心规范（文法、类型系统、确定性内核语义、显式概率、异常、`atomic` 与 `par` 原语、规范/实现分离），类比 Java 语言规范。 | 不是接口层的大模型，不是业务工程框架，也不是外部 MCP 服务。 |
| **Deterministic Kernel** | 确定性内核 | YAANL 中执行结果 100% 确定且可进行数学形式化验证的语义子集（类型、控制流、不可变 SSA、纯符号运算、显式断言/契约）。 | 不是神经网络权重参数或概率采样解码过程。 |
| **Canonical IR & Regular Linear Surface** | 规范 IR 与规整线性投影 | 双视图同构表示（`RFC-0002`）：规范 IR（`yaanl.ir/v1`，带节点 ID 的语义图）为唯一真源；规整线性表面投影（`.yaanl`）为严格可逆的 LL(1)/CFG 视图，服务 LLM 约束解码。 | 不是有损格式化打印，也不是依赖空白缩进的脆弱语法。 |
| **Dual Advisory Comments (`@ai-hint` / `@doc`)** | 前向解码双注释 | 可选非语义元数据（`RFC-0002`）：`@ai-hint` 置于 `impl` 之前以在因果注意力中引导前向解码；`@doc` 置于 `unit` 末尾供人类查看，防前缀注意力污染并保护 KV-Cache 复用。 | 不是可执行语义；严格排除在 `logical_hash` 与形式化验证之外。 |
| **Stochastic Primitive (`infer`)** | 概率推理原语 | 当业务模块允许概率置信度时显式调用神经网络推理的语言原语（类比 `Math.random()`），支持定种重放（`infer.seeded`）与受控采样（`infer.sample`）双模式。 | 不是隐式混入普通确定性语句中的隐蔽副作用。 |
| **StateFrame** | 执行状态帧 | 运行时一等公民中间状态句柄（`RFC-0001 A9`），锚定精确浮点矩阵/KV-Cache 执行路径与子模型交接状态，供 AI-Native 程序员严格沿原路径复现调试。 | 不要求热路径上人类可读；白盒语义投影通过可选 `tool.project` 按需触发。 |
| **Inspection Seam (`seam`)** | 审核与介入接缝 | 显式步骤边界钩子（`TraceOnly`、`AuditHook`、`InterventionGate`），支持审核、挂起与状态介入；只审不改复用 KV-Cache，修改状态则确定性失效旧缓存并派生新轨迹分支。 | 不是零散的临时打印调试语句。 |
| **White-Box / Black-Box Stratification** | 黑白盒分层范式 | 编程与执行模型（`RFC-0001 A10`）：以透明可验证的白盒接缝（`Spec`、控制流、记忆容器、`seam`）框定可互换的黑盒前向解码实现，只要运行时满足锁定 `Spec` 即等价合法。 | 不要求前向合成/编译阶段只存在唯一一份实现变体。 |
| **Execution Consistency** | 执行一致性 | 在完全相同的输入、状态、随机种子及目标环境指纹下，复现完全一致的执行轨迹与输出结果。 | 不等同于业务正确性（一段程序可以 100% 一致地复现同一个业务 Bug 或幻觉）。 |
| **Target Environment Fingerprint** | 目标环境指纹 | 唯一锁定目标运行环境的不可变元组：`(基座权重哈希, 载体/子矩阵/KG 哈希, 推理引擎与算子版本, 确定性分级, 随机种子)`。 | 不是笼统的模型代号（如仅写“7B”或“v2”而无精确权重与引擎指纹）。 |
| **Core Determinism Grades (`D0`/`D1`/`D2`)** | 原始运行时确定性分级 | 层 2 运行时原始能力分级（`RFC-0003`）：`D0`（比特精确张量/KV 重放）、`D1`（贪心输出一致）、`D2`（有界随机采样）；与层 3 外挂业务日志分级（如 `jlog`）彻底解耦。 | 不是写死在编译器里的业务日志级别。 |
| **Hybrid AOT Compilation** | 混合静态编译（AOT） | 将 YAANL 程序的确定性路径下沉编译为传统机器码（借道 Rust/LLVM/WASM），并为知识/工作流路径装配成本最优物理载体的编译过程（含 `dev` / `hotfix` / `release` 模式）。 | 不是运行期把原始指令扔给前沿大模型一步步复演。 |
| **Knowledge & Workflow Carrier** | 知识与工作流载体 | 承载专业知识库与时序工作流约束的可插拔物理后端：硬编码逻辑（L1）、KG/RAG（L2）、微调子矩阵/独立蒸馏子模型（L3）或基座模型（L4）。 | 不是唯一绑定为全量模型蒸馏。 |
| **CarrierResult (`Hit`/`Miss`/`Reject`)** | 三态载体调用协议 | 层 2 统一单载体 ABI（`RFC-0003`）：`Hit`（明确命中）、`Miss`（不在范围，可透传）、`Reject`（显式硬阻断，立刻中止透传）。 | 不是无类型的自由文本或布尔回退。 |
| **Overlay Precedence** | 复合覆盖优先级 | 多类载体叠加共存（如大版本蒸馏权重 + 小版本 KG/硬编码补丁）时的确定性冲突仲裁顺序：`L1 硬编码 > L2 KG/规则补丁 > L3 微调/蒸馏子矩阵 > L4 基座模型`。 | 不是未定义的冲突或概率混合覆盖。 |
| **Degeneration Tiers** | 退化纯度分级 | 静态判定 YAANL 模块对 AI 依赖程度的分级：**Tier A**（纯符号 → 纯机器码，零 AI 运行时）、**Tier B**（封闭域可结晶 → 机器码 + 轻量固化载体）、**Tier C**（开放语义 → 绑定目标模型运行时）。 | 不是宣称开放域自然语言意图识别也能直接编译成纯静态 x86 机器码。 |
| **Dual-Axis Versioning** | 双轴版本锚定 | 在 `yaanl.bundle/v1` 与 `yaanl.lock/v1` 中同时锁定**程序轴**（YAANL 规范与逻辑哈希）与**目标及载体轴**（目标环境指纹与物理载体哈希）。 | 不是只记录 Git Commit 而丢失底层模型与载体版本信息。 |
| **Open Memory Trait & Explicit Memory Container** | 开放四维记忆契约与显式容器 | 面向未来可扩展的四维正交能力契约（保真度、存储形态、时序可变、原子与并发 — `RFC-0004`），标准库预置 `ExactStore`/`TraceLog`/`WorkingBuffer`/`SemanticMemory` 及预留 `LatentMemory`，支持 `.yaanlp` 扩展。 | 不是封闭 4 项硬编码枚举，也不是运行时静默降级无损状态的黑盒分页。 |
| **Mixed-Container Atomic Primitive (`atomic`)** | 混合记忆原子元语 | 作用域事务原语（`atomic(...) [on_abort (...)]`，`RFC-0004`）：对 `AtomicRollback` 容器保证逻辑时钟原子提交/全量回滚，对 `Compensable` 外置容器静态强制要求 `on_abort` 补偿块。 | 不是伪装外置向量库能自动物理回滚的黑盒分布式 2PC。 |
| **Effective Context Limit ($L_{\text{eff}}$)** | 有效无损上下文上限 | 在特定目标模型 $M$ 上实测得到的最大工作上下文长度，在此长度内关键信息召回与推理准确率保持在声明阈值之上。 | 不是模型厂商宣传的最大上下文窗口参数（$L_{\max}$）。 |
| **Specification / Implementation Separation** | 规范与实现分离 | 在语言结构上将不可变、模型无关的形式化契约与验证套件（Specification）同可变、面向特定模型的执行逻辑（Implementation）显式解耦。 | 不是脱离编译器校验的普通注释或文档字符串。 |
| **Semantics-Preserving Rewriting** | 语义等价转写 | 中立工具链操作（`yaanl rewrite`），当底层权重或框架升级时在锁死 `spec_hash` 前提下重构可变实现层并通过形式化与回归验收；具体发布内控外置。 | 不是无契约约束的大模型自由改写代码。 |
| **Cognitive Alignment** | 认知对齐 | 层 4A 接口工具链将自然语言或其他模态输入迭代逼近用户业务意图并转化为 YAANL 表达的过程；本质为工程逼近，需靠迭代收敛。 | 不是可数学证明 100% 零偏差的绝对意图预言机，也不属于语言本体。 |
| **Engineering Handoff Gate (`yaanl.handoff/v1`)** | 工程交接闸门 | 层 4（接口工具链）向层 1/2 交付产物时的硬校验边界，要求 100% 通过语法与静态类型/契约检查、零未决 `Typed Holes` 并附带 `alignment_provenance`。 | 不保证业务需求理解本身绝对没有人类沟通偏差。 |
| **Record-and-Replay I/O Stub** | 出站 I/O 录放桩 | 层 4B 强制出站适配器包装（`RFC-0005`）：正常执行时将外部 MCP/API/二进制响应录制入 `yaanl.trace/v1`，`yaanl replay` 重放时默认回放快照以避免重复外部副作用。 | 不是 Debug 重放时再次触发真实外部扣款/写库 API。 |
| **Debug Feedback Envelope (`yaanl.debug_feedback/v1`)** | 人类 Debug 多模态回流包 | 层 4 标准化工作流数据包（`RFC-0005`），将人类在业务执行或 Debug 时的多模态介入平滑路由至路径 A（单次热纠偏与轨迹分叉）或路径 B（永久认知对齐与 Spec/代码迭代）。 | 不是与轨迹血缘脱节的手工改代码。 |
| **Tri-Modal Business Package (`.yaanlp`)** | 三态业务工具包 | 生态分发归档包（`RFC-0006`）：包含签名 `yaanl.pkg.json`、防上下文膨胀的 `Spec-Only` 存根、规范 IR（`ir/`）、可选 WASM/WIT 或 FFI 原生插件及按基座权重分桶的载体变体。 | 不是缺乏不可伪造纯度签名与双轴模型兼容矩阵的普通源码压缩包。 |
| **Carrier Lazy Mount** | 重型载体显存懒加载 | 面向 LoRA/蒸馏子模型等重型载体的显存生命周期策略（`eager`、`lazy`、`on_demand_swap` — `RFC-0006`），在显存硬预算内热插拔且绝不改变 `D0`/`D1` 数值与轨迹。 | 不是普通 CPU 内存中的代码延迟初始化。 |
| **Structured Deterministic Parallelism (`par ... join`)** | 结构化确定性并行 | 无共享只读 Fork-Join 并行原语（`RFC-0006`）：严格按源码词法序归约输出，并通过单调 `logical_seq` 串行定序共享记忆访问，保障 100% 并发可重放。 | 不是暴露给 YAANL 语言本体的裸 OS 线程与手工 `Mutex` 锁。 |
| **Provenance (`yaanl.prov/v1`)** | 血缘溯源 | 全链路血缘 DAG，将运行期每一项输出和状态变更精确归因至四大根因域之一（`INTERFACE_ALIGNMENT`、`DETERMINISTIC_LOGIC`、`CARRIER_FIDELITY`、`STOCHASTIC_RUNTIME`）。 | 不是非结构化的普通调试打印日志。 |
