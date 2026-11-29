# RFC-0002：核心形式文法、类型系统与规范 IR

- **RFC 编号**：`RFC-0002`
- **状态**：`ACCEPTED`（已决议通过）
- **版本**：`1.2` *（依据 `RFC-0004` 与 `RFC-0006` 修订：开放 `MemTrait`、增补 `atomic`、`pkg` 导入与 `par ... join`）*
- **权威版本**：英文版 [`docs/rfcs/RFC-0002-core-grammar-type-system-ir.md`](../../rfcs/RFC-0002-core-grammar-type-system-ir.md)（如存在语义分歧，以英文版为准）
- **前置依赖**：[`RFC-0001`](./RFC-0001-ai-native-cognitive-paradigm.md)、[需求基线决议 v1.0](../01-requirements-baseline-v1.0.md)
- **覆盖需求**：`C1`、`C3`、`C4`、`C5`、`A1`–`A10`、`T1`（静态纯度分级）、`T2`（逻辑内容哈希）
- **决议日期**：`2026-11-29`

---

## 1. 双视图同构与逻辑身份锚定（`A7`、`T2`）

YAANL 为每一个语义单元定义两种严格同构的表示形态：

1. **规范中间表示（Canonical IR，`yaanl.ir/v1`）** —— **唯一权威源码真源**，是以节点 ID 寻址的强类型结构化图，可确定性序列化为规范 JSON（键序固定、UTF-8、数值标准化）或二进制线格式。
2. **规整线性表面投影（Regular Linear Surface，`.yaanl`）** —— 由无歧义 LL(1)/CFG 文法定义的**一对一无损可逆文本视图**，专用于 LLM 读写及 CFG 约束解码。

### 双射与逻辑哈希不变量
- 严格满足无损往返同构：`parse(print(ir)) == ir`。
- 每个单元基于 `{unit_id, domain, tier, deps, types, spec, impl}` 规范子树计算确定性 **`logical_hash`**。
- **非语义元数据隔离**：可选编码建议注释（`@ai-hint` 与 `@doc`）存入独立 `metadata` 槽位，**严格不参与** `logical_hash` 计算、静态类型检查、形式化验证及机器码编译。

---

## 2. 正式 EBNF 形式文法（零歧义线性表面层）

空白字符（空格、制表符、换行符）仅起分隔 Token 作用，**不承载任何语法语义**。

### 2.1 词法规则
```ebnf
UNIT_REF    ::= '"' [a-z][a-z0-9_.]* '@' [0-9]+ '.' [0-9]+ '.' [0-9]+ '"'
NODE_ID     ::= 'n' [0-9]+                  (* 保留 SSA 绑定符；词法优先级高于 IDENT *)
CONTRACT_ID ::= 'c_' [a-zA-Z0-9_]+          (* 保留契约编号符；词法优先级高于 IDENT *)
IDENT       ::= [a-zA-Z_][a-zA-Z0-9_]*
SEAM_ID     ::= '"' 's_' [a-zA-Z0-9_]+ '"'
INT64       ::= '-'? [0-9]+
FLOAT64     ::= '-'? [0-9]+ '.' [0-9]+
BOOL        ::= 'true' | 'false'
STRING      ::= '"' ( [^"\\] | '\\' ["\\nrt] )* '"'
```

### 2.2 原子单元结构（`A1`、`A2`、`A5`、双注释）
```ebnf
Program      ::= UnitDecl+

UnitDecl     ::= AIHintBlock?
                 'unit' UNIT_REF
                 'domain' Domain 'tier' Tier
                 DepsBlock?
                 TypesBlock?
                 SpecBlock
                 AIHintBlock?
                 ImplBlock
                 HumanDocBlock?

Domain       ::= 'pure' | 'effect' | 'stochastic'
Tier         ::= 'A' | 'B' | 'C'

DepsBlock    ::= 'deps' '{' DepEntry* '}'
DepEntry     ::= 'unit' UNIT_REF ':' Domain '(' TypeList? ')' '->' Type ';'
               | 'pkg' PKG_SYMBOL ':' Domain '(' TypeList? ')' '->' Type ';'
               | 'carrier' STRING ':' 'CarrierRef' '<' Type ',' Type '>' ';'
               | 'mem' STRING ':' 'MemHandle' '<' MemTrait ',' Type '>' ';'
               | 'tool' STRING ':' 'ToolRef' '<' Type ',' Type '>' ';'

PKG_SYMBOL   ::= '"' [a-z][a-z0-9_./-]* '@' [0-9]+ '.' [0-9]+ '.' [0-9]+ '::' [a-zA-Z_][a-zA-Z0-9_]* '"'

(* 开放可扩展记忆 Trait 标识，受 RFC-0004 四维能力画像约束；
   标准库预置 ExactStore, WorkingBuffer, SemanticMemory, TraceLog, LatentMemory *)
MemTrait     ::= IDENT

TypesBlock   ::= 'types' '{' TypeDecl* '}'
TypeDecl     ::= 'record' IDENT '{' FieldDecl (',' FieldDecl)* ','? '}' ';'
               | 'sum' IDENT '[' VariantDecl ('|' VariantDecl)* ']' ';'
FieldDecl    ::= IDENT ':' Type
VariantDecl  ::= IDENT ('(' Type ')')?
```

### 2.3 规范契约块（`A1`、`A4`、`C1`）
```ebnf
SpecBlock    ::= 'spec' '{' SpecItem+ '}'
SpecItem     ::= 'in' IDENT ':' Type ';'
               | 'out' IDENT ':' Type ';'
               | 'pre' CONTRACT_ID ':' '(' PredExpr ')' ';'
               | 'post' CONTRACT_ID ':' '(' PredExpr ')' ';'
               | 'raises' '[' ExcList? ']' ';'

ExcList      ::= IDENT (',' IDENT)*
```

### 2.4 双注释编码建议块（基于前向解码的非对称定位）
```ebnf
(* 置于 unit 头前或 spec 与 impl 之间：在因果注意力视野内引导前向解码 *)
AIHintBlock   ::= '@ai-hint' '{' HintEntry* '}'
HintEntry     ::= IDENT ':' STRING ';'

(* 置于 unit 末尾：防人类散文污染前向注意力，并保持前部 KV-Cache Prefix 可复用 *)
HumanDocBlock ::= '@doc' STRING
```

### 2.5 类型与 SMT 可判定数学谓词子集（`A4`、`C1`）
```ebnf
Type         ::= BaseType ('where' '(' PredExpr ')')?
BaseType     ::= 'Bool' | 'Int64' | 'Float64' | 'Bytes' | 'Text' | 'Unit'
               | 'Seq' '<' Type '>'
               | 'Map' '<' Type ',' Type '>'
               | 'Option' '<' Type '>'
               | 'MemHandle' '<' MemTrait ',' Type '>'
               | 'StateFrame' '<' Type '>'
               | 'CarrierRef' '<' Type ',' Type '>'
               | 'ToolRef' '<' Type ',' Type '>'
               | IDENT

TypeList     ::= Type (',' Type)*

(* 严格可判定谓词文法，优先级固定无歧义：
   =>（最低） < || < && < ! < 比较运算 < +,- < * < 原子项 *)
PredExpr     ::= PredOr ('=>' PredOr)?
PredOr       ::= PredAnd ('||' PredAnd)*
PredAnd      ::= PredNot ('&&' PredNot)*
PredNot      ::= '!' PredNot | PredCmp
PredCmp      ::= PredAdd (CmpOp PredAdd)?
CmpOp        ::= '==' | '!=' | '<' | '<=' | '>' | '>='
PredAdd      ::= PredMul (('+' | '-') PredMul)*
PredMul      ::= PredAtom ('*' PredAtom)*
PredAtom     ::= 'forall' IDENT 'in' INT64 '..' INT64 ':' '(' PredExpr ')'
               | 'len' '(' PathExpr ')'
               | PathExpr
               | Literal
               | '(' PredExpr ')'

PathExpr     ::= (NODE_ID | IDENT) ('.' IDENT)*
Literal      ::= INT64 | FLOAT64 | BOOL | STRING
```

### 2.6 实现块 —— 原子单操作 SSA（`A3`、`A6`、`A9`、`C3`、`C5`）
```ebnf
ImplBlock    ::= 'impl' '{' Stmt* ReturnStmt '}'
BlockBody    ::= '{' Stmt* ReturnStmt '}'

Stmt         ::= SSABind
               | AssertStmt
               | RaiseStmt

SSABind      ::= NODE_ID ':' Type '=' Expr ';'
AssertStmt   ::= 'assert' CONTRACT_ID ':' '(' PredExpr ')'
                 'else' 'raise' IDENT '(' Atom? ')' ';'
RaiseStmt    ::= 'raise' IDENT '(' Atom? ')' ';'
ReturnStmt   ::= 'return' Atom ';'

Atom         ::= NODE_ID | IDENT | Literal | EnumVal
EnumVal      ::= IDENT '.' IDENT

Expr         ::= PureOpExpr
               | CallExpr
               | ConstructExpr
               | FieldExpr
               | MatchExpr
               | LoopExpr
               | TryExpr
               | AtomicExpr
               | ParExpr
               | InferExpr
               | SeamExpr
               | FrameOpExpr
               | MemOpExpr

PureOpExpr   ::= OpName '(' AtomList? ')'
OpName       ::= 'add' | 'sub' | 'mul' | 'div' | 'mod' | 'neg'
               | 'eq' | 'ne' | 'lt' | 'le' | 'gt' | 'ge'
               | 'and' | 'or' | 'not' | 'len' | 'concat' | 'const'

CallExpr     ::= 'call' (UNIT_REF | PKG_SYMBOL) '(' AtomList? ')'
ConstructExpr::= 'record' '.' IDENT '{' FieldInitList? '}'
               | 'sum' '.' IDENT '.' IDENT '(' Atom? ')'
               | 'seq' '[' AtomList? ']'
FieldExpr    ::= 'field' '(' Atom ',' IDENT ')'

MatchExpr    ::= 'match' '(' Atom ')' '{' MatchArm+ '}'
MatchArm     ::= Pattern '=>' BlockBody
               | Pattern '=>' Atom ';'
Pattern      ::= Literal | EnumVal | IDENT '(' IDENT ')' | '_'

LoopExpr     ::= 'loop' '(' LoopBound ')' 'init' '(' IDENT ':' Type '=' Atom ')' BlockBody
LoopBound    ::= 'max' ':' INT64 | 'unbounded'

TryExpr      ::= 'try' BlockBody CatchClause+ FinallyClause?
CatchClause  ::= 'catch' '(' IDENT ':' ExcList ')' BlockBody
FinallyClause::= 'finally' '{' Stmt* '}'

(* 混合记忆容器原子组合元语 —— 受 RFC-0004 原子性轴约束 *)
AtomicExpr   ::= 'atomic' '(' MemRefList ')' BlockBody OnAbortClause?
MemRefList   ::= STRING (',' STRING)*
OnAbortClause::= 'on_abort' '(' IDENT ')' BlockBody

(* 结构化确定性 Fork-Join 并行原语 —— 受 RFC-0006 约束 *)
ParExpr      ::= 'par' '{' ParBranch+ '}' 'join' '(' IdentList ')' '=>' Expr
ParBranch    ::= IDENT ':' Type '=' Expr ';'
IdentList    ::= IDENT (',' IDENT)*

(* 显式概率推理原语 —— 类比 Math.random() *)
InferExpr    ::= 'infer' '.' 'seeded' '(' NamedArgList ')'
               | 'infer' '.' 'sample' '(' NamedArgList ')'

(* 多步执行路径接缝与可选插拔检查工具 *)
SeamExpr     ::= 'seam' SEAM_ID '(' Atom ',' 'mode' ':' SeamMode ')'
SeamMode     ::= 'TraceOnly' | 'AuditHook' | 'InterventionGate'
FrameOpExpr  ::= 'frame' '.' 'value' '(' Atom ')'
               | 'tool' '.' 'project' '(' Atom ',' STRING ')'

(* 显式记忆容器操作 *)
MemOpExpr    ::= 'mem' '.' MemVerb '(' STRING (',' AtomList)? ')'
MemVerb      ::= 'read' | 'write' | 'append' | 'query'

AtomList     ::= Atom (',' Atom)*
FieldInitList::= FieldInit (',' FieldInit)* ','?
FieldInit    ::= IDENT ':' Atom
NamedArgList ::= NamedArg (',' NamedArg)* ','?
NamedArg     ::= IDENT ':' Atom
```

---

## 3. 类型系统、计算域格与静态验证规则

### 3.1 核心类型约束（`A4`）
1. **零隐式类型转换**：`Int64` 与 `Float64`、`Bool` 与 `Int64` 或不同具名 `Record`/`Sum` 之间永不发生隐式转换。
2. **零隐式 `null`**：值缺失必须显式表达为 `Option<T>`（`Some(T) | None`）并通过穷尽 `match` 处理。
3. **SSA 不可变支配性**：单元内每个 `NODE_ID`（`n1`、`n2`…）最多定义一次，且必须严格在使用前定义（契合前向单向依赖）。

### 3.2 计算域偏序格与纯度分级（`A5`、`T1`）

计算域满足严格偏序：
$$\text{pure} \sqsubset \text{effect} \sqsubset \text{stochastic}$$

| 操作类别 | 单元最低域要求 | 说明 |
| :--- | :--- | :--- |
| `PureOpExpr`、`ConstructExpr`、`FieldExpr`、`MatchExpr`、`LoopExpr`、`ParExpr` *（域取分支上界）*、`AssertStmt`、`TryExpr`、调用 `pure` 单元/包 | `pure` | 满足 Tier A 资格，零 AI 运行时依赖 |
| `MemOpExpr`、`AtomicExpr`、`tool.project`、调用 `effect` 单元 | `effect` | 在给定显式外部/记忆状态下完全确定 |
| `InferExpr`（`infer.seeded` / `infer.sample`）、`SeamExpr`、`frame.value`、调用 `stochastic` 单元 | `stochastic` | 显式概率推理与载体域 |

**静态纯度分级硬规则**：
- **`tier A`**：必须声明 `domain pure` 且 `deps` 中零 `carrier` 依赖；100% 可退化编译为独立传统机器码（`T1`）。
- **`tier B`**：允许 `effect` 或 `stochastic` 域绑定封闭域 `carrier`（硬编码 / KG-RAG / 微调子矩阵 / 蒸馏子模型）。
- **`tier C`**：显式声明开放域神经推理，运行期绑定目标模型。

### 3.3 静态形式化验证 vs. 运行期断言（`C1`、`C3`）
- **静态验证（`Spec`）**：`where`、`pre`、`post` 严格限定在 SMT 可判定的 `PredExpr` 子集（线性算术、布尔逻辑、比较、`len`、有界 `forall`）。验证器将 SSA 绑定与前置条件编码为 SMT 约束，自动证明后置契约。
- **循环停机规则**：`loop(max: N)` 可静态证明停机（若超过 `N` 步仍未退出则抛出 `BoundExceeded`）；按 `C5` 灵活原则允许显式声明 `loop(unbounded)`，验证报告自动标记 `termination_verified: false`。
- **运行期验证（`Impl`）**：`assert` 与功能性异常（`try / catch / finally`）覆盖运行期幻觉偏移、载体失败及超出静态 SMT 判定范围的动态不变量。

### 3.4 内置基础功能性异常族（`C5`、`A6`）
语言本体提供五类标准功能性异常（程序员可通过 `raises` 自由扩展）：
- `ContractViolation`
- `HallucinationDrift`
- `BoundExceeded`
- `CarrierFailure`
- `ExternalEffectError`

任意 `try` 块无论正常返回或抛出异常，均保证其 `finally` 块确定性执行清理。

---

## 4. 双注释前向解码规范（彩蛋设计）

| 注释块 | 语法位置 | 语义影响 | 目的与前向 Decode 依据 |
| :--- | :--- | :--- | :--- |
| `@ai-hint { ... }` | **单元前** 或 **`spec` 与 `impl` 之间** | **零**（非语义元数据） | 面向 AI 程序员/优化器的可选扩展建议（载体策略、扩展槽位、优化方向），置于 `impl` 前向解码*之前*以在因果注意力中零返工生效 |
| `@doc "..."` | **单元末尾**（后置） | **零**（非语义元数据） | 面向人类阅读的可选说明，置于代码之后：避免自然语言散文污染前向注意力、先写严谨逻辑再向后总结更准确、可被工具链无损剥离而不破坏前部 KV-Cache 复用 |

---

## 5. Canonical IR Schema（`yaanl.ir/v1`）与结构化反馈协议（`A7`、`A8`）

### 5.1 Canonical IR 单元 JSON 结构
```json
{
  "ir_version": "yaanl.ir/v1",
  "unit_id": "risk.assess_order@1.0.0",
  "logical_hash": "sha256:<canonical-hash-excluding-metadata>",
  "domain": "stochastic",
  "tier": "B",
  "deps": {
    "units": [ ... ],
    "packages": [ ... ],
    "carriers": [ ... ],
    "memories": [ ... ],
    "tools": [ ... ]
  },
  "types": [ ... ],
  "spec": {
    "inputs": [ ... ],
    "outputs": [ ... ],
    "pre": [ { "id": "c_pre_1", "expr": { ... } } ],
    "post": [ { "id": "c_post_1", "expr": { ... } } ],
    "raises": [ "HallucinationDrift", "CarrierFailure", "BoundExceeded" ]
  },
  "impl": {
    "stmts": [
      { "kind": "ssa", "id": "n1", "type": { ... }, "expr": { ... } }
    ],
    "return": { "kind": "node", "id": "n3" }
  },
  "metadata": {
    "ai_hint": { "carrier_strategy": "...", "extension_point": "..." },
    "doc": "可选的后置人类语言说明"
  }
}
```

### 5.2 机器可消费的结构化验证诊断包（`A8`）
解析、静态类型/计算域检查或 SMT 契约验证失败时，工具链输出最小结构化诊断包：

```json
{
  "schema": "yaanl.diag/v1",
  "status": "FAILED",
  "phase": "type_check | domain_check | smt_verify | parse",
  "unit_id": "risk.assess_order@1.0.0",
  "error_code": "E_POSTCONDITION_UNPROVEN",
  "contract_id": "c_post_1",
  "culprit_nodes": ["n7", "n8"],
  "counterexample": {
    "order.amount": 100.0,
    "n6.score": 0.85,
    "res.action": "Action.Approve"
  },
  "minimal_dep_slice": ["n6", "n7", "n8"]
}
```

---

## 6. 首期验证原型规划（`prototype/core/`）

为在推进 `RFC-0003`（混合 AOT 编译器）之前实测检验 `RFC-0002` 文法与 IR 的完备性，将在 `prototype/core/` 中采用 **Python** 构建首个实验原型（状态：`PROTOTYPE`，**随时允许完全推翻重写**）：
1. **词法与 LL(1) 递归下降解析器**：严格实现第 2 节无歧义 EBNF；
2. **双射 Canonical IR 转换器**：验证 `.yaanl ↔ Canonical IR JSON` 无损互转及剥离 `@ai-hint`/`@doc` 的确定性 `logical_hash`；
3. **静态检查器**：SSA 单赋值支配检查、强静态类型检查、计算域偏序与 Tier A/B/C 纯度校验；
4. **结构化诊断输出（`yaanl.diag/v1`）** 与可插拔 SMT 契约校验接口。

---

## 7. 修订历史

| 版本 | 日期 | 摘要 |
| :--- | :--- | :--- |
| `1.0` | `2026-11-29` | 初始冻结核心形式文法、类型系统、双注释（`@ai-hint`/`@doc`）及规范 IR（`yaanl.ir/v1`）。 |
| `1.1` | `2026-11-29` | 依据 `RFC-0004`：将封闭 `MemKind` 枚举放开为开放 `MemTrait` 标识，并增补 `atomic(...) [on_abort (...)]` 原语。 |
| `1.2` | `2026-11-29` | 依据 `RFC-0006` 与全库审计：补充 `pkg` 包导入、`par ... join` 结构化并发原语、`yaanl.ir/v1` 中 `deps.packages` 字段、明确 `NODE_ID`/`CONTRACT_ID` 词法优先级，并在 `PathExpr` 中支持 `NODE_ID`。 |
