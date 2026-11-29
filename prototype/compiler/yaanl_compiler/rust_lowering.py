"""
YAANL Tier A Deterministic Lowering: yaanl.ir/v1 (Pure SSA) -> Idiomatic Rust Source (RFC-0003 Section 3).
Produces warning-free standalone Rust compiling via `rustc --edition 2021` to native machine code
with ZERO AI runtime dependencies.
Status: PROTOTYPE (subject to rewrite).
"""

from __future__ import annotations

from typing import Any


class LoweringError(Exception):
    """Raised when an IR unit cannot be lowered by the Tier A native backend."""


_RUST_KEYWORDS = {
    "as", "async", "await", "break", "const", "continue", "dyn", "else", "enum",
    "extern", "false", "fn", "for", "if", "impl", "in", "let", "loop", "match",
    "mod", "move", "mut", "pub", "ref", "return", "static", "struct", "trait",
    "true", "type", "unsafe", "use", "where", "while",
    # Reserved for future Rust editions
    "abstract", "become", "box", "do", "final", "macro", "override", "priv",
    "try", "typeof", "unsized", "virtual", "yield",
}
_RUST_UNESCAPABLE = {"self", "Self", "super", "crate"}


def _rust_ident(name: str) -> str:
    """Safely escape YAANL identifiers that collide with Rust keywords."""
    if name in _RUST_UNESCAPABLE:
        return f"__yaanl_{name}"
    if name in _RUST_KEYWORDS:
        return f"r#{name}"
    return name


def _rust_type(typ: dict[str, Any]) -> str:
    b = typ["base"]
    prim = {
        "Bool": "bool",
        "Int64": "i64",
        "Float64": "f64",
        "Text": "String",
        "Bytes": "Vec<u8>",
        "Unit": "()",
    }
    if b in prim:
        return prim[b]
    if b == "Seq":
        return f"Vec<{_rust_type(typ['args'][0])}>"
    if b == "Option":
        return f"Option<{_rust_type(typ['args'][0])}>"
    return b


def _rust_lit(lit: dict[str, Any]) -> str:
    t = lit["type"]
    v = lit["value"]
    if t == "Bool":
        return "true" if v else "false"
    if t == "Int64":
        return f"{int(v)}_i64"
    if t == "Float64":
        s = repr(float(v))
        if "." not in s and "e" not in s and "E" not in s:
            s += ".0"
        return f"{s}_f64"
    if t == "Text":
        escaped = (
            str(v)
            .replace("\\", "\\\\")
            .replace('"', '\\"')
            .replace("\n", "\\n")
            .replace("\r", "\\r")
            .replace("\t", "\\t")
        )
        return f'String::from("{escaped}")'
    raise LoweringError(f"Unsupported literal type in Rust lowering: {t}")


def _rust_atom(atom: dict[str, Any]) -> str:
    k = atom["kind"]
    if k == "node":
        return f"{_rust_ident(atom['id'])}.clone()"
    if k == "var":
        return f"{_rust_ident(atom['name'])}.clone()"
    if k == "lit":
        return _rust_lit(atom)
    if k == "enum":
        return f"{_rust_ident(atom['type'])}::{_rust_ident(atom['tag'])}"
    raise LoweringError(f"Unsupported atom kind: {k}")


def _rust_pred(pred: dict[str, Any]) -> str:
    k = pred.get("kind")
    if k == "lit":
        return _rust_lit(pred)
    if k == "path":
        return ".".join(_rust_ident(p) for p in pred["parts"])
    op = pred["op"]
    if op == "!":
        return f"(!({_rust_pred(pred['operand'])}))"
    if op == "len":
        return f"({_rust_pred(pred['target'])}.len() as i64)"
    if op == "=>":
        return f"((!({_rust_pred(pred['left'])})) || ({_rust_pred(pred['right'])}))"
    if op == "forall":
        return (
            f"({pred['start']}_i64..{pred['end']}_i64)"
            f".all(|{_rust_ident(pred['var'])}| {_rust_pred(pred['body'])})"
        )
    return f"({_rust_pred(pred['left'])} {op} {_rust_pred(pred['right'])})"


def _rust_pattern(pat: dict[str, Any]) -> str:
    k = pat["kind"]
    if k == "wildcard":
        return "_"
    if k == "lit":
        return _rust_lit(pat)
    if k == "enum":
        return f"{pat['type']}::{pat['tag']}"
    if k == "variant_bind":
        return f"{pat['tag']}({pat['var']})"
    if k == "var":
        return pat["name"]
    raise LoweringError(f"Unsupported match pattern: {k}")


def _lower_block(block: dict[str, Any], indent: int) -> str:
    pad = " " * indent
    inner = " " * (indent + 4)
    lines = ["{"]
    for st in block["stmts"]:
        lines.append(_lower_stmt(st, indent + 4))
    lines.append(f"{inner}Ok({_rust_atom(block['return'])})")
    lines.append(f"{pad}}}")
    return "\n".join(lines)


def _lower_stmt(st: dict[str, Any], indent: int) -> str:
    pad = " " * indent
    k = st["kind"]
    if k == "ssa":
        nid = st["id"]
        rtyp = _rust_type(st["type"])
        rexpr = _lower_expr(st["expr"], indent)
        return f"{pad}let {nid}: {rtyp} = {rexpr};"
    if k == "assert":
        cond = _rust_pred(st["pred"])
        arg = _rust_atom(st["arg"]) if st.get("arg") is not None else 'String::from("")'
        return f'{pad}if !({cond}) {{ return Err(format!("{st["exc"]}:{{:?}}", {arg})); }}'
    if k == "raise":
        arg = _rust_atom(st["arg"]) if st.get("arg") is not None else 'String::from("")'
        return f'{pad}return Err(format!("{st["exc"]}:{{:?}}", {arg}));'
    raise LoweringError(f"Unsupported statement kind: {k}")


def _lower_expr(expr: dict[str, Any], indent: int) -> str:
    pad = " " * indent
    inner = " " * (indent + 4)
    op = expr["op"]

    if op == "pure_op":
        name = expr["name"]
        args = [_rust_atom(a) for a in expr["args"]]
        if name == "const":
            return args[0]
        bin_map = {
            "add": "+",
            "sub": "-",
            "mul": "*",
            "div": "/",
            "mod": "%",
            "eq": "==",
            "ne": "!=",
            "lt": "<",
            "le": "<=",
            "gt": ">",
            "ge": ">=",
            "and": "&&",
            "or": "||",
        }
        if name in bin_map:
            return f"({args[0]} {bin_map[name]} {args[1]})"
        if name == "neg":
            return f"(-({args[0]}))"
        if name == "not":
            return f"(!({args[0]}))"
        if name == "len":
            return f"({args[0]}.len() as i64)"
        if name == "concat":
            return f"format!(\"{{}}{{}}\", {args[0]}, {args[1]})"
        raise LoweringError(f"Unsupported pure_op: {name}")

    if op == "record":
        fields = ", ".join(f"{_rust_ident(f['name'])}: {_rust_atom(f['value'])}" for f in expr["fields"])
        return f"{_rust_ident(expr['type'])} {{ {fields} }}"

    if op == "sum":
        if expr.get("payload") is not None:
            return f"{_rust_ident(expr['type'])}::{_rust_ident(expr['tag'])}({_rust_atom(expr['payload'])})"
        return f"{_rust_ident(expr['type'])}::{_rust_ident(expr['tag'])}"

    if op == "seq":
        items = ", ".join(_rust_atom(a) for a in expr["items"])
        return f"vec![{items}]"

    if op == "field":
        return f"({_rust_atom(expr['target'])}.{_rust_ident(expr['field'])}.clone())"

    if op == "match":
        scrut = _rust_atom(expr["scrutinee"])
        lines = [f"match {scrut} {{"]
        for arm in expr["arms"]:
            pat = _rust_pattern(arm["pattern"])
            b = arm["body"]
            if b["kind"] == "atom":
                lines.append(f"{inner}{pat} => {_rust_atom(b['atom'])},")
            else:
                blk = _lower_block(b["block"], indent + 4)
                lines.append(f"{inner}{pat} => (|| -> Result<_, String> {blk})()?,")
        lines.append(f"{pad}}}")
        return "\n".join(lines)

    if op == "par":
        # Structured deterministic fork-join via std::thread::scope;
        # joins strictly in lexical declaration order (RFC-0006 Section 4.2)
        lines = ["std::thread::scope(|__s| -> Result<_, String> {"]
        for idx, br in enumerate(expr["branches"]):
            bexpr = _lower_expr(br["expr"], indent + 8)
            btype = _rust_type(br["type"])
            lines.append(
                f"{inner}let __h_{idx} = __s.spawn(|| -> Result<{btype}, String> {{ Ok({bexpr}) }});"
            )
        for idx, br in enumerate(expr["branches"]):
            lines.append(
                f'{inner}let {br["name"]} = __h_{idx}.join().map_err(|_| String::from("ParPanic"))??;'
            )
        jexpr = _lower_expr(expr["join_expr"], indent + 4)
        lines.append(f"{inner}Ok({jexpr})")
        lines.append(f"{pad}}})?")
        return "\n".join(lines)

    if op == "try":
        body = _lower_block(expr["body"], indent + 4)
        lines = ["{"]
        lines.append(f"{inner}let __res: Result<_, String> = (|| -> Result<_, String> {body})();")
        lines.append(f"{inner}let __handled: Result<_, String> = match __res {{")
        lines.append(f"{inner}    Ok(__v) => Ok(__v),")
        lines.append(f"{inner}    Err(__err) => {{")
        first = True
        for c in expr["catches"]:
            cond = " || ".join(f'__err.starts_with("{ex}:")' for ex in c["exceptions"])
            kw = "if" if first else "else if"
            first = False
            cbody = _lower_block(c["body"], indent + 12)
            lines.append(f"{inner}        {kw} {cond} {{")
            lines.append(f"{inner}            let {c['var']}: String = __err.clone();")
            lines.append(f"{inner}            (|| -> Result<_, String> {cbody})()")
            lines.append(f"{inner}        }}")
        lines.append(f"{inner}        else {{ Err(__err) }}")
        lines.append(f"{inner}    }}")
        lines.append(f"{inner}}};")
        if expr.get("finally"):
            for fst in expr["finally"]:
                lines.append(_lower_stmt(fst, indent + 4))
        lines.append(f"{inner}__handled?")
        lines.append(f"{pad}}}")
        return "\n".join(lines)

    raise LoweringError(f"Expression op '{op}' is not supported in Tier A pure native lowering")


def _rust_cli_parse(name: str, typ: dict[str, Any], arg_idx: int) -> str:
    b = typ["base"]
    rname = _rust_ident(name)
    if b == "Float64":
        return f'    let {rname}: f64 = args[{arg_idx}].parse::<f64>().expect("invalid f64 for {name}");'
    if b == "Int64":
        return f'    let {rname}: i64 = args[{arg_idx}].parse::<i64>().expect("invalid i64 for {name}");'
    if b == "Bool":
        return f'    let {rname}: bool = args[{arg_idx}].parse::<bool>().expect("invalid bool for {name}");'
    if b == "Text":
        return f"    let {rname}: String = args[{arg_idx}].clone();"
    raise LoweringError(f"CLI harness only supports scalar inputs (Bool/Int64/Float64/Text), got '{b}'")


def lower_tier_a_to_rust(ir_unit: dict[str, Any], *, include_main: bool = True) -> str:
    """Lower a verified Tier A (domain pure) yaanl.ir/v1 unit into standalone Rust source."""
    if ir_unit["tier"] != "A" or ir_unit["domain"] != "pure":
        raise LoweringError(
            f"Tier A native lowering requires 'domain pure tier A'; "
            f"unit '{ir_unit['unit_id']}' is 'domain {ir_unit['domain']} tier {ir_unit['tier']}'"
        )

    lines: list[str] = [
        f"// Auto-generated by YAANL Hybrid AOT Compiler (M2 Prototype — RFC-0003)",
        f"// Unit:         {ir_unit['unit_id']}",
        f"// Spec Hash:    {ir_unit.get('spec_hash', '')}",
        f"// Logical Hash: {ir_unit.get('logical_hash', '')}",
        "#![allow(unused_variables, dead_code, unused_parens, clippy::all)]",
        "",
    ]

    # Emit algebraic types
    for td in ir_unit.get("types", []):
        if td["kind"] == "record":
            lines.append("#[derive(Debug, Clone, PartialEq)]")
            lines.append(f"pub struct {_rust_ident(td['name'])} {{")
            for f in td["fields"]:
                lines.append(f"    pub {_rust_ident(f['name'])}: {_rust_type(f['type'])},")
            lines.append("}")
            lines.append("")
        elif td["kind"] == "sum":
            lines.append("#[derive(Debug, Clone, PartialEq)]")
            lines.append(f"pub enum {_rust_ident(td['name'])} {{")
            for v in td["variants"]:
                if v.get("payload"):
                    lines.append(f"    {_rust_ident(v['tag'])}({_rust_type(v['payload'])}),")
                else:
                    lines.append(f"    {_rust_ident(v['tag'])},")
            lines.append("}")
            lines.append("")

    # Emit core unit function
    spec = ir_unit["spec"]
    params = ", ".join(f"{_rust_ident(inp['name'])}: {_rust_type(inp['type'])}" for inp in spec["inputs"])
    out_typ = _rust_type(spec["outputs"][0]["type"])
    out_raw_name = spec["outputs"][0]["name"]
    out_name = _rust_ident(out_raw_name)

    lines.append(f"pub fn run({params}) -> Result<{out_typ}, String> {{")

    # Enforce input refinement & pre contracts at entry
    for inp in spec["inputs"]:
        if inp["type"].get("where") is not None:
            cond = _rust_pred(inp["type"]["where"])
            lines.append(f'    if !({cond}) {{ return Err(String::from("ContractViolation:in_{inp["name"]}")); }}')
    for pre in spec.get("pre", []):
        cond = _rust_pred(pre["expr"])
        lines.append(f'    if !({cond}) {{ return Err(String::from("ContractViolation:{pre["id"]}")); }}')

    # Emit SSA impl body
    for st in ir_unit["impl"]["stmts"]:
        lines.append(_lower_stmt(st, 4))
    lines.append(f"    let {out_name}: {out_typ} = {_rust_atom(ir_unit['impl']['return'])};")

    # Enforce output refinement & post contracts before returning
    if spec["outputs"][0]["type"].get("where") is not None:
        cond = _rust_pred(spec["outputs"][0]["type"]["where"])
        lines.append(f'    if !({cond}) {{ return Err(String::from("ContractViolation:out_{out_raw_name}")); }}')
    for post in spec.get("post", []):
        cond = _rust_pred(post["expr"])
        lines.append(f'    if !({cond}) {{ return Err(String::from("ContractViolation:{post["id"]}")); }}')

    lines.append(f"    Ok({out_name})")
    lines.append("}")
    lines.append("")

    if include_main:
        lines.append("fn main() {")
        lines.append("    let args: Vec<String> = std::env::args().collect();")
        expected_args = len(spec["inputs"]) + 1
        lines.append(f'    if args.len() != {expected_args} {{')
        lines.append(f'        eprintln!("Expected {len(spec["inputs"])} arguments, got {{}}", args.len() - 1);')
        lines.append("        std::process::exit(2);")
        lines.append("    }")
        for idx, inp in enumerate(spec["inputs"], start=1):
            lines.append(_rust_cli_parse(inp["name"], inp["type"], idx))
        call_args = ", ".join(_rust_ident(inp["name"]) for inp in spec["inputs"])
        lines.append(f"    match run({call_args}) {{")
        if out_typ in ("f64", "i64", "bool", "String"):
            lines.append('        Ok(val) => println!("{}", val),')
        else:
            lines.append('        Ok(val) => println!("{:?}", val),')
        lines.append("        Err(err) => {")
        lines.append('            eprintln!("{}", err);')
        lines.append("            std::process::exit(1);")
        lines.append("        }")
        lines.append("    }")
        lines.append("}")
        lines.append("")

    return "\n".join(lines)
