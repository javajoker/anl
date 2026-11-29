# RFC-0004：开放记忆容器契约、混合原子组合、轨迹重放与血缘溯源

- **RFC 编号**：`RFC-0004`
- **状态**：`ACCEPTED`（已决议通过）
- **版本**：`1.0`
- **权威版本**：英文版 [`docs/rfcs/RFC-0004-memory-contracts-trace-provenance.md`](../../rfcs/RFC-0004-memory-contracts-trace-provenance.md)（如存在语义分歧，以英文版为准）
- **前置依赖**：[`RFC-0001`](./RFC-0001-ai-native-cognitive-paradigm.md)、[`RFC-0002 (v1.2)`](./RFC-0002-core-grammar-type-system-ir.md)、[`RFC-0003`](./RFC-0003-hybrid-aot-compiler-carriers.md)
- **覆盖需求**：`E1`、`T4`、`A9`，以及 `E2` 运行时事件钩子与面向未来的记忆扩展能力
- **决议日期**：`2026-11-29`

---

## 1. 开放四维记忆能力 Trait 模型（`E1` — 兼容未来 AI 演进）

若在语言本体文法中将记忆类型写死为封闭枚举，未来一旦涌现新型 AI 记忆范式（如持久 KV-Cache 池、测试时训练快权重、时序衰减情景记忆或 CRDT 多智能体黑板），核心文法将被迫破坏性修改。

因此，层 1（`RFC-0002 v1.1+`）采用**开放的 `MemHandle<Trait, T>` 契约模型**，由**四维正交数学能力轴**刻画。所有标准库与第三方 `.yaanlp` 记忆容器必须声明其机器可读的**记忆能力画像（Memory Capability Profile）**：

| 能力轴 | 取值空间 | 静态与运行期保证 |
| :--- | :--- | :--- |
| **1. 保真度轴（Fidelity）** | `Lossless` \| `BoundedLossy(metric, bound)` \| `LatentOpaque(target_fp)` | 严格区分比特无损符号状态（`100%`）、有界近似检索（如 Recall@K）以及指纹绑定的连续张量/KV/快权重态（支持 `D0` 精确重放） |
| **2. 存储形态轴（Representation）** | `Symbolic` \| `IndexGraph` \| `TensorParametric` | 声明底层数据形态而不将语言文法耦合至具体存储引擎 |
| **3. 时序可变轴（Mutability）** | `AppendOnly` \| `VersionedMVCC` \| `BoundedEvicting(cap)` \| `TemporalDecaying(policy)` | 声明写入生命周期、容量淘汰策略或时间衰减语义 |
| **4. 原子与并发轴（Atomicity）** | `AtomicRollback` \| `Compensable` \| `CRDTConvergent` | 判定容器在 `atomic(...)` 块内支持原生暂存回滚，还是需显式补偿或 CRDT 收敛 |

> **向后与未来兼容保证**：未来任意新 AI 记忆技术均可通过 `.yaanlp` 业务包（`RFC-0006`）声明其四维能力画像无缝接入，**YAANL 语言本体文法零破坏升级**，同时保持完整的无损/有损混用、容量上限与原子性静态检查。

---

## 2. 标准库基础记忆容器（`E1`）

层 3 标准库预置 **4 个基础实现 + 1 个神经潜空间记忆预留规范位**，由 AI 程序员按业务显式选用（类比 `Set` / `Map` / `List`）：

| 标准容器 | 四维能力画像 | 定性契约与量化边界 |
| :--- | :--- | :--- |
| **`ExactStore<K, V>`** | `Lossless` · `Symbolic` · `VersionedMVCC` · `AtomicRollback` | 100% 比特无损键值存储，支持 MVCC 快照与逻辑时钟定序；缺失键返回 `Option<V>`（零 `null`） |
| **`TraceLog<T>`** | `Lossless` · `Symbolic` · `AppendOnly` · `AtomicRollback` *(暂存)* | 100% 比特无损只追加不可变日志；每条自动绑定 `(logical_seq, unit_id, node_id)`，支撑重放与审计 |
| **`WorkingBuffer<T>`** | `Lossless` · `Symbolic` · `BoundedEvicting(cap)` · `AtomicRollback` | 显式有界上下文缓冲，绑定目标模型实测有效无损上限 `cap <= L_eff(M)`；强制声明显式溢出策略（`RaiseBoundExceeded` 或显式 `EvictPolicy`），**严禁静默有损摘要** |
| **`SemanticMemory<Q, V>`** *(含 `GraphMemory`)* | `BoundedLossy(Recall@K, >= r)` · `IndexGraph` · `VersionedMVCC` · `Compensable` | 显式有损语义/图检索，返回带置信度与血缘引用的 `Seq<ScoredHit<V>>`；强制公开 `recall_at_k_bound`、`embedding_model_hash` 与 `index_hash` |
| **`LatentMemory<T>`** *(预留规范位)* | `LatentOpaque(target_fp)` · `TensorParametric` · `VersionedMVCC` · `AtomicRollback` | 面向持久 KV-Cache 池、循环隐状态与快权重参数记忆的标准预留 Trait；精确重放需配合 `D0` 确定性等级 |

---

## 3. 混合容器原子组合元语（`atomic`）

当 AI 程序员在同一步业务中混合读写多个记忆容器（例如同时修改 `ExactStore`、追加 `TraceLog`、更新 `WorkingBuffer` 并写入 `SemanticMemory`）时，若中途触发异常（`BoundExceeded`、`HallucinationDrift`、`CarrierFailure`），缺乏原子元语将导致**状态撕裂（Torn State）**并破坏确定性重放。

### 3.1 语言层极简元语（`RFC-0002 v1.1+`）
```yaanl
n_res: OutType = atomic(m_exact, m_buf, m_trace) {
  ... // 在单一逻辑事务下混合读写多个记忆容器
  return val;
} on_abort (e) {
  ... // 仅当包含 Atomicity = Compensable 的容器时，静态检查器强制要求提供补偿块
};
```

### 3.2 静态双层原子性分级保证（绝不开空头支票）
1. **原生可回滚容器（`Atomicity = AtomicRollback`）**：
   - 运行时在 `atomic` 作用域内执行暂存写（Staged Writes）。
   - 正常退出时所有容器在**单一单调逻辑时钟序号（`logical_seq`）下原子提交**，杜绝并发交错读到写了一半的撕裂态。
   - 若块内抛出未捕获异常，运行时对全部 `AtomicRollback` 容器 **100% 确定性全量回滚**。
2. **外置/不可瞬间回滚容器（`Atomicity = Compensable`，如外置向量库）**：
   - 静态检查器扫描 `atomic(...)` 列表中的所有句柄；
   - 一旦包含 `Compensable` 容器，编译器**静态强制**提供显式 `on_abort (e) { ... }` 补偿逻辑（或要求将其移出 `atomic` 交由层 3 Saga 套件异步最终一致处理），编译期根除“误以为外置库已自动回滚”的分布式陷阱。

---

## 4. 原生执行路径录制、精确重放与分叉热介入（`A9`、`T4`）

### 4.1 执行轨迹协议（`yaanl.trace/v1`）
原生面向 **AI-Native 程序员与自动化调试工具链**设计，**热路径不以人类可读为前提**：

```json
{
  "trace_version": "yaanl.trace/v1",
  "trace_id": "tr_01J...",
  "parent_branch": null,
  "branch_point_seq": null,
  "bundle_fingerprint": "sha256:<双轴产物指纹>",
  "determinism_grade": "D0",
  "events": [
    {
      "logical_seq": 42,
      "unit_id": "risk.assess_order@1.0.0",
      "node_id": "n4",
      "kind": "INFER | SEAM | MEM_OP | ATOMIC_COMMIT | ATOMIC_ABORT | EXCEPTION | INTERVENTION",
      "input_hash": "sha256:...",
      "output_hash": "sha256:...",
      "tensor_path_ref": "cas://tensors/<sha256>",
      "kv_cache_ref": "cas://kv/<sha256>",
      "carrier_prov": { "layer": "L3_SUBMATRIX", "hash": "sha256:..." }
    }
  ]
}
```

### 4.2 精确路径重放、不可变分叉介入与可选投影
- **精确重放（`yaanl replay --trace <id> --stop-at <seam_id>`）**：
  - 在 `D0` 确定性等级下，严格沿已录制的 `logical_seq` 全序（含并发定序事件）逐帧复现浮点矩阵与 KV-Cache 执行路径。
- **介入即分叉（Fork-on-Intervention）**：
  - 在 `seam` 仅审核不修改状态时，零重算复用原 `kv_cache_ref`。
  - 一旦在断点修改中间状态，运行时确定性作废下游旧 `kv_cache_ref`，**自动派生不可变新轨迹分支**（`parent_branch = tr_01J...`, `branch_point_seq = 42`）并记录 `INTERVENTION` 事件，原轨迹完好保留以便机器精准 Diff。
- **可选插拔语义投影**：
  - 仅在需要人类查看时，由 AI 程序员显式按需调用 `tool.project(frame, projector)` 投影指定帧，主路径零额外开销。

---

## 5. 全链路血缘与四维故障归因（`T4`）

所有输出值与状态变更均挂载血缘元数据（`yaanl.prov/v1`），形成可追溯血缘 DAG，支持将任意运行异常精确归因至四大根因域之一：

| 归因域 | 精确根因锚点 |
| :--- | :--- |
| `INTERFACE_ALIGNMENT` | 层 4 接口工具链对齐输入与交接产物哈希 |
| `DETERMINISTIC_LOGIC` | 精确 `unit_id`、`node_id`、`logical_hash` 与确定性输入 |
| `CARRIER_FIDELITY` | 命中载体层级（`L1`/`L2`/`L3`）、载体版本哈希及 `Hit`/`Miss`/`Reject` 记录 |
| `STOCHASTIC_RUNTIME` | `target_fingerprint`、随机种子/采样参数、`determinism_grade` 与 `tensor_path_ref` |

---

## 6. 运行时原语事件总线（支撑类 `jlog` 外挂业务套件）

为保持层 2 极简并支撑丰富的业务可观测生态（承接 `RFC-0003` 第 5.2 节）：
- 层 2 运行时仅发射严格有序、零业务逻辑的**原语事件流**（`unit_enter`、`unit_exit`、`seam_hit`、`infer_done`、`atomic_commit`、`atomic_abort`、`exception_raised`、`mem_op`）。
- 业务可观测套件（如类 `jlog` 分级日志包 `jlog-yaanl`、合规归档器、能耗延迟分析器、人工审核告警器）均作为标准 **`.yaanlp` 业务包**（`RFC-0006`）订阅该事件流，由 AI 程序员按业务灵活配置分级与路由，无需改动语言本体代码。
