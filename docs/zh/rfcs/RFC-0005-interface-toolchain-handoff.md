# RFC-0005：外围多模态接口工具链、工程交接闸门与人机闭环工作流

- **RFC 编号**：`RFC-0005`
- **状态**：`ACCEPTED`（已决议通过）
- **版本**：`1.0`
- **权威版本**：英文版 [`docs/rfcs/RFC-0005-interface-toolchain-handoff.md`](../../rfcs/RFC-0005-interface-toolchain-handoff.md)（如存在语义分歧，以英文版为准）
- **前置依赖**：[`RFC-0001`](./RFC-0001-ai-native-cognitive-paradigm.md)、[`RFC-0002 (v1.2)`](./RFC-0002-core-grammar-type-system-ir.md)、[`RFC-0003`](./RFC-0003-hybrid-aot-compiler-carriers.md)、[`RFC-0004`](./RFC-0004-memory-contracts-trace-provenance.md)
- **覆盖需求**：`I1`（多模态适配与认知对齐）、`T4`（接口层归因）、`A8`–`A10`（AI 自驱与人类业务 Debug 闭环）
- **决议日期**：`2026-11-29`

---

## 1. 层 4 严格边界与内部双子层解耦架构

层 4（外围接口工具链）**明确不属于 YAANL 语言本体（层 1）**。它独立迭代演进，且可独立调用前沿大模型，与层 2 编译产物中的轻量化载体/子模型完全解耦。

```text
[外部多模态世界]
  人类自然语言 / 文档 / 遗留源码 / 机器可执行程序 / REST·gRPC / MCP·A2A
        │                                                            ▲
        v                                                            │
+--------------------------------------------------------------------+----+
| 子层 4A：认知对齐与意图逼近层                                           |
|  - 多模态/自然语言需求 --> 候选 YAANL Spec + @ai-hint + 验收用例        |
|  - 遗留源码 --> 规格提取与渐进重写 (Strangler Rewrite)                  |
|  - 人类 Debug 多模态反馈 --> 运行态补丁 或 需求/代码永久迭代            |
+-------------------------------------------------------------------------+
        │  === 工程交接闸门 (yaanl.handoff/v1) ===
        │  （100% 通过语法解析与静态类型/契约合法校验；零未决空洞）
        v
+-------------------------------------------------------------------------+
| 层 1–3：YAANL 语言本体、混合 AOT 编译器、运行时与标准库                 |
+-------------------------------------------------------------------------+
        ^                                                            │
        │ 入站驱动 (Inbound)                                         v 出站调用 (Outbound)
+-------------------------------------------------------------------------+
| 子层 4B：确定性协议桥接与自驱控制面                                     |
|  - Inbound：强类型 UI/CLI 校验、SDK/FFI/WASM 宿主、自动暴露 MCP Server  |
|  - Outbound：MCP / REST / 遗留二进制封装为 ToolRef + I/O 录放桩         |
|  - AI 工具链自驱控制面（MCP / JSON-RPC）+ 不收敛熔断回流                |
+-------------------------------------------------------------------------+
```

---

## 2. 工程交接闸门协议（`yaanl.handoff/v1`）

虽然自然语言认知对齐（子层 4A）本质上是不断逼近客户业务需求的迭代过程（`1.6`、`2.2`），但**任何跨过边界交付给层 1/2 的产物必须通过确定性的工程交接闸门**：

### 2.1 构建期代码/规范交接
- `100%` 通过 `RFC-0002` 语法解析与静态类型/计算域/纯度合法性检查；
- 零未决歧义空洞（`Typed Holes` 未消除前停留在子层 4A 的 `NEEDS_ALIGNMENT` 状态，严禁流入层 2 编译）；
- 强制附带 **`alignment_provenance`** 血缘信封，无缝贯通 `RFC-0004` 的 `INTERFACE_ALIGNMENT` 归因域：
  ```json
  {
    "handoff_version": "yaanl.handoff/v1",
    "handoff_kind": "SPEC_UPDATE | FULL_UNIT | RUNTIME_STATE_PATCH",
    "source_modality": "natural_language | multimodal_doc | legacy_source | human_debug_feedback",
    "alignment_model": "<模型标识与版本>",
    "source_snapshot_hash": "sha256:<原始输入或对话快照哈希>",
    "origin_trace_ref": "tr_01J...（可选，Debug 回流时填写）"
  }
  ```

### 2.2 运行期入站参数校验闸门
- 外部非结构化请求（对话文本、HTTP JSON、MCP 参数）在子层 4B 内严格校验并转换为目标 YAANL 单元的精确 `Spec` 输入类型（`Record`、`Sum`、精化约束）；非法输入在层 4 直接拦截返回结构化错误，绝不带脏类型进入内核。

---

## 3. 双向协议桥接与强制 I/O 录放桩

### 3.1 入站与出站生态互通
- **入站驱动**：编译后的 `.yaanlb` 产物对外提供传统程序绑定（Rust/C FFI、WASM Component Model、REST/gRPC），并可基于 `Spec` 自动生成 **MCP Server Tool** 与 **A2A Agent Card** 暴露给已有 AI 协议生态。
- **出站遗留软件与协议对接**：
  - **黑盒封装调用（`ToolRef<In, Out>`）**：外部 MCP Tool、REST/gRPC 接口与已编译遗留机器程序封装为强类型 `effect` 域 `ToolRef` 存根（可由 MCP JSON Schema / OpenAPI / Protobuf / WIT 自动生成）；
  - **白盒渐进迁移（Strangler Rewrite）**：遗留源码经子层 4A 提取锁定 `Spec` 契约与回归用例后，交由 AI-Native 程序员逐步重写为原生 YAANL 单元。

### 3.2 强制出站 I/O 录放桩（保护 `T2` 与 `A9` 确定性重放）
外部 API、MCP 工具与遗留二进制程序受实时外部环境影响且常带不可逆副作用。因此，子层 4B 的所有出站 `ToolRef` 适配器必须内置 **I/O 录放桩（Record-and-Replay Stub）**：
- **正常执行**：将 `(tool_ref, request_hash, response_bytes, status, logical_seq)` 锚入 `yaanl.trace/v1`；
- **重放调试（`yaanl replay`）**：默认直接回放已录制的响应快照——确保 **`100%` 重放一致且零重复外部副作用**；
- **实网回归模式（`--live-io`）**：仅在显式开启时重新发起真实外部系统调用。

---

## 4. AI 工具链自驱控制面与不收敛熔断回流

将 YAANL 全套工具链能力（`parse`、`verify`、`build`、`replay`、`inspect`、`recompile`、`rewrite`）封装为统一的机器控制面（原生支持 **MCP** 与 **JSON-RPC**），支撑 AI-Native 程序员与 AI 项目经理自驱闭环。

### 不可满足与震荡熔断护栏
若子层 4A 产出的 `Spec` 自身存在业务矛盾（不可满足契约），自驱 AI 在层 1/2 无论如何改 `Impl` 都无法收敛。控制面强制内置熔断检测：
- 一旦验证器判定 `Spec` 不可满足（`E_SPEC_UNSAT`），或针对同一 `contract_id` 连续 $K$ 轮自动修补无收敛 / `logical_hash` 往复震荡；
- 立刻中止自驱循环并抛出 **`ESCALATE_TO_ALIGNMENT`**，携带最小 `yaanl.diag/v1` 反例诊断包回流至子层 4A 修正业务规范。

---

## 5. 人类业务 Debug 多模态介入与代码迭代闭环工作流

工具链在支持 AI 自驱的同时，必须原生支撑**人类在业务执行或事后 Debug 过程中的介入**——人类通过自然语言、截图、政策文档等多模态方式表达纠偏意图，自然衔接回认知对齐、需求逼近与代码迭代流程。

### 5.1 Debug 上下文回流包（`yaanl.debug_feedback/v1`）
当人类在 `InterventionGate` 断点介入或回溯历史执行（可按需调用 `RFC-0004` 外挂的 `tool.project(frame, projector)` 查看状态）时，工作流工具自动封装标准化回流包：
- 精确执行锚点：`(trace_id, seam_id, logical_seq, bundle_fingerprint)`
- 四维血缘切片（`yaanl.prov/v1`）
- 人类多模态纠偏输入（自然语言指令、标注图表、规则文本等）

### 5.2 双路径人类介入工作流

```text
[人类在断点或事后 Debug 发起多模态介入]
       │
       v  （封装 yaanl.debug_feedback/v1 回流包）
[子层 4A：介入意图识别与认知对齐]
       │
       ├── 路径 A：单次运行态热纠偏（仅修复本次执行，不动已部署代码）
       │     1. 将人类自然语言意图翻译为强类型 StateFrame 状态补丁
       │     2. 通过工程交接闸门 (yaanl.handoff/v1) 静态校验
       │     3. 注入断点 --> 派生不可变新轨迹分支 (RFC-0004)、失效下游旧 KV-Cache 并恢复执行
       │
       └── 路径 B：永久性需求逼近与代码迭代（沉淀为新版本程序）
             1. 回流认知对齐层修正 Spec 契约与验收测试用例
             2. 更新后的 Spec 通过工程交接闸门交付层 1/2
             3. 驱动 AI-Native 程序员迭代 Impl 并走 hotfix / release 重编 (RFC-0003)
             4. 基于原始失败轨迹执行确定性重放回归验证，确认修复生效
```

- **全链路血缘不断裂**：无论走路径 A（单次分叉轨迹）还是路径 B（新程序轴版本 + `alignment_provenance`），均可 `100%` 追溯至触发本次变更的原始执行轨迹与人类介入快照。
