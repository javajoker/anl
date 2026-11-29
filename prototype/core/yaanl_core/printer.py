"""
Bijective Canonical IR (yaanl.ir/v1) -> Regular Linear Surface (.yaanl) Printer (RFC-0002 v1.2).
Guarantees parse(print(ir)) == ir (modulo hashes/canonical dict ordering).
Status: PROTOTYPE (subject to rewrite).
"""

from __future__ import annotations

from typing import Any


def _escape_str(s: str) -> str:
    return (
        s.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
        .replace("\t", "\\t")
    )


def _fmt_str(s: str) -> str:
    return f'"{_escape_str(s)}"'


def _fmt_lit(lit: dict[str, Any]) -> str:
    t = lit["type"]
    v = lit["value"]
    if t == "Bool":
        return "true" if v else "false"
    if t == "Int64":
        return str(int(v))
    if t == "Float64":
        s = repr(float(v))
        if "." not in s and "e" not in s and "E" not in s:
            s += ".0"
        return s
    if t == "Text":
        return _fmt_str(str(v))
    raise ValueError(f"Unsupported literal type: {t}")


def _fmt_type(typ: dict[str, Any]) -> str:
    base = typ["base"]
    if base == "MemHandle":
        out = f"MemHandle<{typ['trait']}, {_fmt_type(typ['args'][0])}>"
    elif "args" in typ and typ["args"]:
        args_str = ", ".join(_fmt_type(a) for a in typ["args"])
        out = f"{base}<{args_str}>"
    else:
        out = base
    if "where" in typ and typ["where"] is not None:
        out += f" where ({_fmt_pred(typ['where'])})"
    return out


_PRED_PREC = {
    "=>": 1,
    "||": 2,
    "&&": 3,
    "!": 4,
    "==": 5,
    "!=": 5,
    "<": 5,
    "<=": 5,
    ">": 5,
    ">=": 5,
    "+": 6,
    "-": 6,
    "*": 7,
}


def _fmt_pred(node: dict[str, Any], parent_prec: int = 0) -> str:
    kind = node.get("kind")
    if kind == "lit":
        return _fmt_lit(node)
    if kind == "path":
        return ".".join(node["parts"])

    op = node["op"]
    if op == "forall":
        return f"forall {node['var']} in {node['start']}..{node['end']} : ({_fmt_pred(node['body'])})"
    if op == "len":
        return f"len({_fmt_pred(node['target'])})"
    if op == "!":
        prec = _PRED_PREC["!"]
        inner = _fmt_pred(node["operand"], prec)
        res = f"!{inner}"
        return f"({res})" if prec < parent_prec else res

    prec = _PRED_PREC[op]
    left = _fmt_pred(node["left"], prec)
    right = _fmt_pred(node["right"], prec + 1)
    res = f"{left} {op} {right}"
    return f"({res})" if prec < parent_prec else res


def _fmt_atom(atom: dict[str, Any]) -> str:
    kind = atom["kind"]
    if kind == "node":
        return atom["id"]
    if kind == "var":
        return atom["name"]
    if kind == "lit":
        return _fmt_lit(atom)
    if kind == "enum":
        return f"{atom['type']}.{atom['tag']}"
    raise ValueError(f"Unknown atom kind: {kind}")


def _fmt_pattern(pat: dict[str, Any]) -> str:
    kind = pat["kind"]
    if kind == "wildcard":
        return "_"
    if kind == "lit":
        return _fmt_lit(pat)
    if kind == "enum":
        return f"{pat['type']}.{pat['tag']}"
    if kind == "variant_bind":
        return f"{pat['tag']}({pat['var']})"
    if kind == "var":
        return pat["name"]
    raise ValueError(f"Unknown pattern kind: {kind}")


def _fmt_block(block: dict[str, Any], indent: int) -> str:
    pad = " " * indent
    inner_pad = " " * (indent + 2)
    lines = ["{"]
    for stmt in block["stmts"]:
        lines.append(_fmt_stmt(stmt, indent + 2))
    lines.append(f"{inner_pad}return {_fmt_atom(block['return'])};")
    lines.append(f"{pad}}}")
    return "\n".join(lines)


def _fmt_stmt(stmt: dict[str, Any], indent: int) -> str:
    pad = " " * indent
    kind = stmt["kind"]
    if kind == "ssa":
        expr_str = _fmt_expr(stmt["expr"], indent)
        return f"{pad}{stmt['id']}: {_fmt_type(stmt['type'])} = {expr_str};"
    if kind == "assert":
        arg_str = _fmt_atom(stmt["arg"]) if stmt.get("arg") is not None else ""
        return f"{pad}assert {stmt['id']} : ({_fmt_pred(stmt['pred'])}) else raise {stmt['exc']}({arg_str});"
    if kind == "raise":
        arg_str = _fmt_atom(stmt["arg"]) if stmt.get("arg") is not None else ""
        return f"{pad}raise {stmt['exc']}({arg_str});"
    raise ValueError(f"Unknown stmt kind: {kind}")


def _fmt_expr(expr: dict[str, Any], indent: int) -> str:
    pad = " " * indent
    inner_pad = " " * (indent + 2)
    op = expr["op"]

    if op == "pure_op":
        args = ", ".join(_fmt_atom(a) for a in expr["args"])
        return f"{expr['name']}({args})"
    if op == "call":
        args = ", ".join(_fmt_atom(a) for a in expr["args"])
        return f"call {_fmt_str(expr['target'])}({args})"
    if op == "record":
        fields = ", ".join(f"{f['name']}: {_fmt_atom(f['value'])}" for f in expr["fields"])
        return f"record.{expr['type']} {{ {fields} }}" if fields else f"record.{expr['type']} {{}}"
    if op == "sum":
        payload = _fmt_atom(expr["payload"]) if expr.get("payload") is not None else ""
        return f"sum.{expr['type']}.{expr['tag']}({payload})"
    if op == "seq":
        items = ", ".join(_fmt_atom(a) for a in expr["items"])
        return f"seq [{items}]"
    if op == "field":
        return f"field({_fmt_atom(expr['target'])}, {expr['field']})"
    if op == "match":
        lines = [f"match ({_fmt_atom(expr['scrutinee'])}) {{"]
        for arm in expr["arms"]:
            pat_s = _fmt_pattern(arm["pattern"])
            body = arm["body"]
            if body["kind"] == "atom":
                lines.append(f"{inner_pad}{pat_s} => {_fmt_atom(body['atom'])};")
            else:
                lines.append(f"{inner_pad}{pat_s} => {_fmt_block(body['block'], indent + 2)}")
        lines.append(f"{pad}}}")
        return "\n".join(lines)
    if op == "loop":
        b = expr["bound"]
        b_str = f"max: {b['value']}" if b["kind"] == "max" else "unbounded"
        init = expr["init"]
        header = f"loop ({b_str}) init ({init['name']}: {_fmt_type(init['type'])} = {_fmt_atom(init['value'])}) "
        return header + _fmt_block(expr["body"], indent)
    if op == "try":
        out = "try " + _fmt_block(expr["body"], indent)
        for c in expr["catches"]:
            excs = " | ".join(c["exceptions"])
            out += f" catch ({c['var']}: {excs}) " + _fmt_block(c["body"], indent)
        if expr.get("finally") is not None:
            flines = [" finally {"]
            for st in expr["finally"]:
                flines.append(_fmt_stmt(st, indent + 2))
            flines.append(f"{pad}}}")
            out += "\n".join(flines)
        return out
    if op == "atomic":
        handles = ", ".join(_fmt_str(h) for h in expr["handles"])
        out = f"atomic({handles}) " + _fmt_block(expr["body"], indent)
        if expr.get("on_abort") is not None:
            ab = expr["on_abort"]
            out += f" on_abort ({ab['var']}) " + _fmt_block(ab["body"], indent)
        return out
    if op == "par":
        lines = ["par {"]
        for br in expr["branches"]:
            bexpr = _fmt_expr(br["expr"], indent + 2)
            lines.append(f"{inner_pad}{br['name']}: {_fmt_type(br['type'])} = {bexpr};")
        jvars = ", ".join(expr["join_vars"])
        jexpr = _fmt_expr(expr["join_expr"], indent)
        lines.append(f"{pad}}} join ({jvars}) => {jexpr}")
        return "\n".join(lines)
    if op == "infer":
        args = ", ".join(f"{a['name']}: {_fmt_atom(a['value'])}" for a in expr["args"])
        return f"infer.{expr['mode']}({args})"
    if op == "seam":
        return f"seam {_fmt_str(expr['seam_id'])}({_fmt_atom(expr['frame'])}, mode: {expr['mode']})"
    if op == "frame.value":
        return f"frame.value({_fmt_atom(expr['frame'])})"
    if op == "tool.project":
        return f"tool.project({_fmt_atom(expr['frame'])}, {_fmt_str(expr['tool'])})"
    if op == "mem":
        all_args = [_fmt_str(expr["handle"])] + [_fmt_atom(a) for a in expr["args"]]
        return f"mem.{expr['verb']}({', '.join(all_args)})"
    raise ValueError(f"Unknown expr op: {op}")


def _fmt_ai_hint(hints: dict[str, str]) -> str:
    lines = ["@ai-hint {"]
    for k, v in hints.items():
        lines.append(f"  {k}: {_fmt_str(v)};")
    lines.append("}")
    return "\n".join(lines)


def print_unit(ir_unit: dict[str, Any]) -> str:
    """Project a yaanl.ir/v1 Canonical IR unit back to Regular Linear Surface (.yaanl)."""
    sections: list[str] = []
    meta = ir_unit.get("metadata") or {}

    if meta.get("unit_ai_hint"):
        sections.append(_fmt_ai_hint(meta["unit_ai_hint"]))

    sections.append(
        f"unit {_fmt_str(ir_unit['unit_id'])}\n"
        f"domain {ir_unit['domain']} tier {ir_unit['tier']}"
    )

    deps = ir_unit.get("deps") or {}
    dep_lines: list[str] = []
    for u in deps.get("units", []):
        ps = ", ".join(_fmt_type(p) for p in u["params"])
        dep_lines.append(f"  unit {_fmt_str(u['ref'])} : {u['domain']} ({ps}) -> {_fmt_type(u['returns'])};")
    for p in deps.get("packages", []):
        ps = ", ".join(_fmt_type(a) for a in p["params"])
        dep_lines.append(f"  pkg {_fmt_str(p['ref'])} : {p['domain']} ({ps}) -> {_fmt_type(p['returns'])};")
    for c in deps.get("carriers", []):
        dep_lines.append(f"  carrier {_fmt_str(c['name'])} : {_fmt_type(c['type'])};")
    for m in deps.get("memories", []):
        dep_lines.append(f"  mem {_fmt_str(m['name'])} : {_fmt_type(m['type'])};")
    for t in deps.get("tools", []):
        dep_lines.append(f"  tool {_fmt_str(t['name'])} : {_fmt_type(t['type'])};")
    if dep_lines:
        sections.append("deps {\n" + "\n".join(dep_lines) + "\n}")

    types = ir_unit.get("types") or []
    if types:
        tlines: list[str] = []
        for td in types:
            if td["kind"] == "record":
                fs = ", ".join(f"{f['name']}: {_fmt_type(f['type'])}" for f in td["fields"])
                tlines.append(f"  record {td['name']} {{ {fs} }};")
            elif td["kind"] == "sum":
                vs = " | ".join(
                    f"{v['tag']}({_fmt_type(v['payload'])})" if v.get("payload") else v["tag"]
                    for v in td["variants"]
                )
                tlines.append(f"  sum {td['name']} [ {vs} ];")
        sections.append("types {\n" + "\n".join(tlines) + "\n}")

    spec = ir_unit["spec"]
    slines: list[str] = []
    for inp in spec["inputs"]:
        slines.append(f"  in {inp['name']} : {_fmt_type(inp['type'])};")
    for outp in spec["outputs"]:
        slines.append(f"  out {outp['name']} : {_fmt_type(outp['type'])};")
    for pre in spec.get("pre", []):
        slines.append(f"  pre {pre['id']} : ({_fmt_pred(pre['expr'])});")
    for post in spec.get("post", []):
        slines.append(f"  post {post['id']} : ({_fmt_pred(post['expr'])});")
    if spec.get("raises"):
        slines.append(f"  raises [ {', '.join(spec['raises'])} ];")
    sections.append("spec {\n" + "\n".join(slines) + "\n}")

    if meta.get("ai_hint"):
        sections.append(_fmt_ai_hint(meta["ai_hint"]))

    sections.append("impl " + _fmt_block(ir_unit["impl"], 0))

    if meta.get("doc") is not None:
        sections.append(f"@doc {_fmt_str(meta['doc'])}")

    return "\n\n".join(sections) + "\n"
