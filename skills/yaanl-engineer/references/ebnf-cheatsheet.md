# YAANL EBNF & Authoring Cheatsheet (`RFC-0002 v1.2`)

## Unit Skeleton (Strict Top-to-Bottom Causal Order)

```yaanl
unit "namespace.unit_name@1.0.0"
domain pure tier A            // domain: pure | effect | stochastic; tier: A | B | C

deps {                        // optional
  unit    "ns.helper@1.0.0"             : pure (Int64) -> Int64;
  pkg     "yaanl.std/jlog@1.2.0::emit"  : effect (AuditEntry) -> Unit;
  carrier "model.v1"                    : CarrierRef<InType, OutType>;
  mem     "state_store"                 : MemHandle<ExactStore, ValType>;
  tool    "human.projector"             : ToolRef<StateFrame<OutType>, Text>;
}

types {                       // optional
  record Order { id: Text, amount: Float64 };
  sum    Action [ Approve | Hold | Retry(Int64) ];
}

spec {                        // REQUIRED, strictly before impl
  in  amount : Float64 where (amount > 0.0);
  in  is_vip : Bool;
  out final  : Float64 where (final > 0.0 && final <= amount);
  pre  c_pre_1  : (amount >= 1.0);
  post c_post_1 : (is_vip == true => final <= amount * 0.9);
  raises [ HallucinationDrift, BoundExceeded ];
}

@ai-hint {                    // OPTIONAL, BEFORE impl (zero-semantics metadata)
  strategy: "pure tier A native lowering";
}

impl {                        // REQUIRED, Atomic Single-Operation SSA
  n1: Float64 = mul(amount, 0.9);
  n2: Float64 = match (is_vip) {
    true  => n1;
    false => amount;
  };
  return n2;
}

@doc "Optional trailing human-facing explanation (zero-semantics metadata)."
```

## Pure Operators (`PureOpExpr`)
- Arithmetic (identical `Int64` or `Float64` operands; zero implicit coercion): `add`, `sub`, `mul`, `div`, `mod`, `neg`, `const`
- Comparisons (identical operand types → `Bool`): `eq`, `ne`, `lt`, `le`, `gt`, `ge`
- Boolean (`Bool` → `Bool`): `and`, `or`, `not`
- Collections/Text: `len(Seq|Text|Bytes) -> Int64`, `concat(Text, Text) -> Text`

## Control Flow, Atomics, Concurrency & Stochastic Primitives
- `match (atom) { true => a; false => b; }` (exhaustive on `Bool` / `Sum` or `_`)
- `loop (max: 10) init (acc: Int64 = 0) { ... return next; }` or `loop (unbounded) ...`
- `try { ... } catch (e: ExcA | ExcB) { ... } finally { ... }`
- `atomic("m1", "m2") { ... } on_abort (e) { ... }` (`on_abort` required if any handle is `Compensable`)
- `par { b1: T1 = ...; b2: T2 = ...; } join (b1, b2) => record.Out { a: b1, b: b2 }` (strict lexical join order)
- `infer.seeded(carrier: "c", input: n1, seed: s)` / `infer.sample(carrier: "c", input: n1, max_k: 3, min_conf: 0.8)`
- `seam "s_id"(n_frame, mode: TraceOnly | AuditHook | InterventionGate)`
- `frame.value(n_frame)` / `tool.project(n_frame, "tool_name")`
- `mem.read("h")` / `mem.write("h", v)` / `mem.append("h", v)` / `mem.query("h", q)`
