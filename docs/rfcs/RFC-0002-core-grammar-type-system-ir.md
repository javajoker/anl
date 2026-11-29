# RFC-0002: Core Formal Grammar, Type System & Canonical IR

- **RFC ID**: `RFC-0002`
- **Status**: `ACCEPTED`
- **Version**: `1.2` *(Updated per `RFC-0004` & `RFC-0006`: open `MemTrait`, `atomic`, `pkg` import, `par ... join`)*
- **Authoritative Edition**: English (`docs/rfcs/RFC-0002-core-grammar-type-system-ir.md`)
- **Companion Chinese Edition**: [`docs/zh/rfcs/RFC-0002-core-grammar-type-system-ir.md`](../zh/rfcs/RFC-0002-core-grammar-type-system-ir.md)
- **Depends On**: [`RFC-0001`](./RFC-0001-ai-native-cognitive-paradigm.md), [Requirements Baseline v1.0](../en/01-requirements-baseline-v1.0.md)
- **Requirements Covered**: `C1`, `C3`, `C4`, `C5`, `A1`–`A10`, `T1` (static purity), `T2` (logical hashing)
- **Resolved Date**: `2026-11-29`

---

## 1. Dual Representation & Logical Identity (`A7`, `T2`)

YAANL defines two strictly isomorphic representations of every semantic unit:

1. **Canonical IR (`yaanl.ir/v1`)** — The **single authoritative source of truth**, represented as a typed, node-ID-addressed graph serialized deterministically to canonical JSON (sorted keys, UTF-8, normalized numbers) or binary wire format.
2. **Regular Linear Surface Form (`.yaanl`)** — A **1-to-1 bijective, lossless text projection** defined by an unambiguous LL(1)/CFG grammar tailored for LLM reading/writing and CFG-constrained decoding.

### Bijection & Logical Hash Invariants
- `parse(print(ir)) == ir` (structural isomorphism modulo key ordering).
- Every unit computes a deterministic **`logical_hash`** over its canonical `{unit_id, domain, tier, deps, types, spec, impl}` subtree.
- **Zero-Semantics Metadata Exclusion**: Non-semantic advisory annotations (`@ai-hint` and `@doc`) are stored under `metadata` and are **strictly excluded** from `logical_hash`, static type checking, formal verification, and compiled machine code.

---

## 2. Formal EBNF Grammar (Zero-Ambiguity Linear Surface)

All whitespace (spaces, tabs, newlines) serves strictly as token separation and carries **zero syntactic meaning**.

### 2.1 Lexical Rules
```ebnf
UNIT_REF    ::= '"' [a-z][a-z0-9_.]* '@' [0-9]+ '.' [0-9]+ '.' [0-9]+ '"'
NODE_ID     ::= 'n' [0-9]+                  (* Reserved SSA binding token; takes lexer precedence over IDENT *)
CONTRACT_ID ::= 'c_' [a-zA-Z0-9_]+          (* Reserved contract token; takes lexer precedence over IDENT *)
IDENT       ::= [a-zA-Z_][a-zA-Z0-9_]*
SEAM_ID     ::= '"' 's_' [a-zA-Z0-9_]+ '"'
INT64       ::= '-'? [0-9]+
FLOAT64     ::= '-'? [0-9]+ '.' [0-9]+
BOOL        ::= 'true' | 'false'
STRING      ::= '"' ( [^"\\] | '\\' ["\\nrt] )* '"'
```

### 2.2 Unit Structure (`A1`, `A2`, `A5`, Dual Comments)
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

(* Open extensible memory trait identifier governed by RFC-0004 4-axis capability profiles;
   standard built-ins include ExactStore, WorkingBuffer, SemanticMemory, TraceLog, LatentMemory *)
MemTrait     ::= IDENT

TypesBlock   ::= 'types' '{' TypeDecl* '}'
TypeDecl     ::= 'record' IDENT '{' FieldDecl (',' FieldDecl)* ','? '}' ';'
               | 'sum' IDENT '[' VariantDecl ('|' VariantDecl)* ']' ';'
FieldDecl    ::= IDENT ':' Type
VariantDecl  ::= IDENT ('(' Type ')')?
```

### 2.3 Specification Block (`A1`, `A4`, `C1`)
```ebnf
SpecBlock    ::= 'spec' '{' SpecItem+ '}'
SpecItem     ::= 'in' IDENT ':' Type ';'
               | 'out' IDENT ':' Type ';'
               | 'pre' CONTRACT_ID ':' '(' PredExpr ')' ';'
               | 'post' CONTRACT_ID ':' '(' PredExpr ')' ';'
               | 'raises' '[' ExcList? ']' ';'

ExcList      ::= IDENT (',' IDENT)*
```

### 2.4 Dual-Comment Advisory Blocks (Forward-Decode Asymmetric Placement)
```ebnf
(* Pre-Unit or Between Spec & Impl: Guides autoregressive forward decoding *)
AIHintBlock   ::= '@ai-hint' '{' HintEntry* '}'
HintEntry     ::= IDENT ':' STRING ';'

(* Post-Unit Trailing Block: Prevents prefix attention contamination & preserves KV-Cache *)
HumanDocBlock ::= '@doc' STRING
```

### 2.5 Types & Decidable SMT Predicate Fragment (`A4`, `C1`)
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

(* Strictly decidable predicate grammar with fixed unambiguous precedence:
   => (lowest) < || < && < ! < comparisons < +,- < * < atoms *)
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

### 2.6 Implementation Block — Atomic Single-Operation SSA (`A3`, `A6`, `A9`, `C3`, `C5`)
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

(* Mixed-Container Atomic Composition Primitive — governed by RFC-0004 Atomicity Axis *)
AtomicExpr   ::= 'atomic' '(' MemRefList ')' BlockBody OnAbortClause?
MemRefList   ::= STRING (',' STRING)*
OnAbortClause::= 'on_abort' '(' IDENT ')' BlockBody

(* Structured Deterministic Fork-Join Parallelism — governed by RFC-0006 *)
ParExpr      ::= 'par' '{' ParBranch+ '}' 'join' '(' IdentList ')' '=>' Expr
ParBranch    ::= IDENT ':' Type '=' Expr ';'
IdentList    ::= IDENT (',' IDENT)*

(* Explicit Stochastic Primitives — analogous to Math.random() *)
InferExpr    ::= 'infer' '.' 'seeded' '(' NamedArgList ')'
               | 'infer' '.' 'sample' '(' NamedArgList ')'

(* Multi-Step Execution Seam & Optional Pluggable Inspection *)
SeamExpr     ::= 'seam' SEAM_ID '(' Atom ',' 'mode' ':' SeamMode ')'
SeamMode     ::= 'TraceOnly' | 'AuditHook' | 'InterventionGate'
FrameOpExpr  ::= 'frame' '.' 'value' '(' Atom ')'
               | 'tool' '.' 'project' '(' Atom ',' STRING ')'

(* Explicit Memory Container Operations *)
MemOpExpr    ::= 'mem' '.' MemVerb '(' STRING (',' AtomList)? ')'
MemVerb      ::= 'read' | 'write' | 'append' | 'query'

AtomList     ::= Atom (',' Atom)*
FieldInitList::= FieldInit (',' FieldInit)* ','?
FieldInit    ::= IDENT ':' Atom
NamedArgList ::= NamedArg (',' NamedArg)* ','?
NamedArg     ::= IDENT ':' Atom
```

---

## 3. Type System, Domain Lattice & Static Verification Rules

### 3.1 Core Type Guarantees (`A4`)
1. **No Implicit Coercion**: `Int64` and `Float64`, `Bool` and `Int64`, or distinct `Record`/`Sum` types never implicitly convert.
2. **No Implicit `null`**: Absence of value is strictly modeled via `Option<T>` (`Some(T) | None`) and must be exhaustively matched.
3. **SSA Immutability**: Every `NODE_ID` (`n1`, `n2`, ...) MUST be defined **at most once** within a unit and MUST be defined **before** any use in lexical/dataflow order (strict forward-decode dominance).

### 3.2 Computation Domain Lattice & Purity Classification (`A5`, `T1`)

Define the strict partial order of domains:
$$\text{pure} \sqsubset \text{effect} \sqsubset \text{stochastic}$$

| Operation Category | Minimum Required Unit Domain | Notes |
| :--- | :--- | :--- |
| `PureOpExpr`, `ConstructExpr`, `FieldExpr`, `MatchExpr`, `LoopExpr`, `ParExpr` *(domain = max of branches)*, `AssertStmt`, `TryExpr`, calling `pure` unit/pkg | `pure` | Tier A eligible; zero AI runtime dependency |
| `MemOpExpr`, `AtomicExpr`, `tool.project`, calling `effect` unit | `effect` | Deterministic given explicit external/memory state |
| `InferExpr` (`infer.seeded` / `infer.sample`), `SeamExpr`, `frame.value`, calling `stochastic` unit | `stochastic` | Explicit neural/carrier domain |

**Static Tier Rules**:
- **`tier A`** REQUIRES `domain pure` AND zero `carrier` declarations in `deps`. Compiles to standalone traditional machine code (`T1`).
- **`tier B`** ALLOWS `effect` or `stochastic` domains with closed-domain `carrier` bindings (Hardcode / KG-RAG / Sub-Matrix / Distilled Sub-Model).
- **`tier C`** DECLARES open-domain neural inference binding to a target model runtime.

### 3.3 Static Formal Verification vs. Runtime Assertions (`C1`, `C3`)
- **Static Verification (`Spec`)**: `where`, `pre`, and `post` predicates are restricted to the decidable `PredExpr` fragment (linear arithmetic, boolean connectives, comparisons, `len`, bounded `forall`). The verifier translates SSA bindings + `pre` + `where` into SMT constraints and attempts to prove `post` for all valid inputs.
- **Loop Termination Rule**: `loop(max: N)` is statically provably terminating (and raises `BoundExceeded` if the exit condition is not met within `N` iterations); `loop(unbounded)` is permitted under `C5` flexibility, and the verifier records `termination_verified: false` in the unit's verification report.
- **Runtime Verification (`Impl`)**: `assert` statements and functional exceptions (`try / catch / finally`) handle runtime hallucination drift, carrier errors, and dynamic invariants outside static SMT decidability.

### 3.4 Standard Built-in Functional Exceptions (`C5`, `A6`)
The Language Core defines five standard functional exception types (extensible by programmers via `raises`):
- `ContractViolation`
- `HallucinationDrift`
- `BoundExceeded`
- `CarrierFailure`
- `ExternalEffectError`

Every `try` block guarantees deterministic execution of its `finally` block regardless of normal return or exception propagation.

---

## 4. Dual-Comment Forward-Decoding Specification

| Annotation | Placement | Semantic Impact | Purpose & Rationale |
| :--- | :--- | :--- | :--- |
| `@ai-hint { ... }` | **Pre-Unit** or **Between `spec` and `impl`** | **Zero** (non-semantic metadata) | Optional advisory hints (carrier preferences, extension points, optimization guidance) injected *before* `impl` autoregressive forward decoding so the AI programmer receives guidance within causal attention without re-generation |
| `@doc "..."` | **Post-Unit** (trailing end of `unit`) | **Zero** (non-semantic metadata) | Optional human-readable explanation placed *after* the code so natural-language prose never contaminates forward-decoding attention, reflects finalized code accurately, and can be stripped cleanly without invalidating KV-Cache prefixes |

---

## 5. Canonical IR Schema (`yaanl.ir/v1`) & Verification Feedback Schema (`A7`, `A8`)

### 5.1 Canonical IR Unit JSON Structure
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
    "doc": "Optional human-facing trailing documentation"
  }
}
```

### 5.2 Machine-Consumable Verification Feedback Packet (`A8`)
Whenever parsing, static type/domain checking, or SMT contract verification fails, Layer 1/2 tooling MUST emit a structured diagnostic packet:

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

## 6. Validation Prototype Plan (`prototype/core/`)

To empirically stress-test `RFC-0002` before advancing to `RFC-0003` (Hybrid AOT Compiler), an initial experimental prototype (`Status: PROTOTYPE`, explicitly subject to complete rewrite) will be implemented in **Python** under `prototype/core/` covering:
1. **Lexer & Recursive-Descent LL(1) Parser** matching Section 2 EBNF with zero ambiguity;
2. **Bijective Canonical IR Converter** (`yaanl -> Canonical IR JSON -> yaanl` round-trip verification + `logical_hash` excluding `@ai-hint` / `@doc`);
3. **Static Verifier**: SSA dominance & single-assignment check, strong type & refinement well-formedness check, Domain Lattice & Tier A/B/C purity enforcement;
4. **Structured Diagnostic Emitter** (`yaanl.diag/v1`) + pluggable SMT contract verification hook (e.g., Z3 for decidable `Spec` contracts).

---

## 7. Revision History

| Version | Date | Summary |
| :--- | :--- | :--- |
| `1.0` | `2026-11-29` | Initial frozen Core Formal Grammar, Type System, Dual Comments (`@ai-hint`/`@doc`), and Canonical IR (`yaanl.ir/v1`). |
| `1.1` | `2026-11-29` | Per `RFC-0004`: replaced closed `MemKind` enum with open `MemTrait` identifier and added `atomic(...) [on_abort (...)]` primitive. |
| `1.2` | `2026-11-29` | Per `RFC-0006` & consistency audit: added `pkg` dependency import, `par ... join` structured concurrency primitive, `deps.packages` in `yaanl.ir/v1`, explicit lexer precedence for `NODE_ID`/`CONTRACT_ID`, and `NODE_ID` support in `PathExpr`. |
