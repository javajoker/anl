"""
YAANL Recursive-Descent LL(1) Parser implementing RFC-0002 v1.2 EBNF -> yaanl.ir/v1.
Status: PROTOTYPE (subject to rewrite).
"""

from __future__ import annotations

import re
from typing import Any

from .diagnostics import YAANLParseError
from .ir import IR_VERSION, attach_hashes
from .lexer import Token, tokenize

UNIT_REF_RE = re.compile(r"^[a-z][a-z0-9_.]*@[0-9]+\.[0-9]+\.[0-9]+$")
PKG_SYMBOL_RE = re.compile(r"^[a-z][a-z0-9_./-]*@[0-9]+\.[0-9]+\.[0-9]+::[a-zA-Z_][a-zA-Z0-9_]*$")
SEAM_ID_RE = re.compile(r"^s_[a-zA-Z0-9_]+$")

PURE_OPS = {
    "add",
    "sub",
    "mul",
    "div",
    "mod",
    "neg",
    "eq",
    "ne",
    "lt",
    "le",
    "gt",
    "ge",
    "and",
    "or",
    "not",
    "len",
    "concat",
    "const",
}

MEM_VERBS = {"read", "write", "append", "query"}
SEAM_MODES = {"TraceOnly", "AuditHook", "InterventionGate"}
PRIM_TYPES = {"Bool", "Int64", "Float64", "Bytes", "Text", "Unit"}
GENERIC_1_TYPES = {"Seq", "Option", "StateFrame"}
GENERIC_2_TYPES = {"Map", "CarrierRef", "ToolRef"}


class Parser:
    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.pos = 0
        self.current_unit_id = "<unknown>"

    def peek(self, offset: int = 0) -> Token:
        idx = self.pos + offset
        if idx >= len(self.tokens):
            return self.tokens[-1]
        return self.tokens[idx]

    def advance(self) -> Token:
        tok = self.tokens[self.pos]
        if self.pos < len(self.tokens) - 1:
            self.pos += 1
        return tok

    def expect(self, kind: str, desc: str | None = None) -> Token:
        tok = self.peek()
        if tok.kind != kind:
            expected = desc or kind
            raise YAANLParseError(
                f"Expected {expected}, got {tok.kind} ({tok.value!r})",
                tok.line,
                tok.col,
                self.current_unit_id,
            )
        return self.advance()

    def expect_ident_like(self, desc: str = "identifier") -> Token:
        """Accept IDENT or contextual keywords where an identifier name is unambiguously expected (e.g. field/hint names)."""
        tok = self.peek()
        if tok.kind == "IDENT" or tok.kind.startswith("KW_"):
            return self.advance()
        raise YAANLParseError(
            f"Expected {desc}, got {tok.kind} ({tok.value!r})",
            tok.line,
            tok.col,
            self.current_unit_id,
        )

    # ---------- Program & Unit ----------

    def parse_program(self) -> list[dict[str, Any]]:
        units: list[dict[str, Any]] = []
        while self.peek().kind != "EOF":
            units.append(self.parse_unit())
        if not units:
            tok = self.peek()
            raise YAANLParseError("Program must contain at least one unit declaration", tok.line, tok.col)
        return units

    def parse_unit(self) -> dict[str, Any]:
        unit_hint = self.parse_ai_hint() if self.peek().kind == "AT_AI_HINT" else None

        self.expect("KW_UNIT", "'unit'")
        uid_tok = self.expect("STRING", "UNIT_REF string")
        if not UNIT_REF_RE.match(uid_tok.value):
            raise YAANLParseError(
                f"Invalid UNIT_REF {uid_tok.value!r}; expected 'namespace.name@X.Y.Z'",
                uid_tok.line,
                uid_tok.col,
            )
        self.current_unit_id = uid_tok.value

        self.expect("KW_DOMAIN", "'domain'")
        domain = self.parse_domain()
        self.expect("KW_TIER", "'tier'")
        tier_tok = self.expect("IDENT", "Tier ('A' | 'B' | 'C')")
        if tier_tok.value not in ("A", "B", "C"):
            raise YAANLParseError(
                f"Invalid tier {tier_tok.value!r}; expected 'A', 'B', or 'C'",
                tier_tok.line,
                tier_tok.col,
                self.current_unit_id,
            )

        deps = (
            self.parse_deps()
            if self.peek().kind == "KW_DEPS"
            else {"units": [], "packages": [], "carriers": [], "memories": [], "tools": []}
        )
        types = self.parse_types() if self.peek().kind == "KW_TYPES" else []
        spec = self.parse_spec()
        impl_hint = self.parse_ai_hint() if self.peek().kind == "AT_AI_HINT" else None
        impl = self.parse_impl()
        doc = self.parse_human_doc() if self.peek().kind == "AT_DOC" else None

        metadata: dict[str, Any] = {}
        if unit_hint is not None:
            metadata["unit_ai_hint"] = unit_hint
        if impl_hint is not None:
            metadata["ai_hint"] = impl_hint
        if doc is not None:
            metadata["doc"] = doc

        ir_unit = {
            "ir_version": IR_VERSION,
            "unit_id": uid_tok.value,
            "domain": domain,
            "tier": tier_tok.value,
            "deps": deps,
            "types": types,
            "spec": spec,
            "impl": impl,
            "metadata": metadata,
        }
        return attach_hashes(ir_unit)

    def parse_domain(self) -> str:
        tok = self.peek()
        if tok.kind in ("KW_PURE", "KW_EFFECT", "KW_STOCHASTIC"):
            return self.advance().value
        raise YAANLParseError(
            f"Expected domain ('pure' | 'effect' | 'stochastic'), got {tok.value!r}",
            tok.line,
            tok.col,
            self.current_unit_id,
        )

    # ---------- Deps ----------

    def parse_deps(self) -> dict[str, list[dict[str, Any]]]:
        self.expect("KW_DEPS", "'deps'")
        self.expect("LBRACE", "'{'")
        deps: dict[str, list[dict[str, Any]]] = {
            "units": [],
            "packages": [],
            "carriers": [],
            "memories": [],
            "tools": [],
        }
        while self.peek().kind != "RBRACE":
            tok = self.peek()
            if tok.kind == "KW_UNIT":
                self.advance()
                ref = self.expect("STRING", "UNIT_REF")
                if not UNIT_REF_RE.match(ref.value):
                    raise YAANLParseError(f"Invalid UNIT_REF {ref.value!r}", ref.line, ref.col, self.current_unit_id)
                self.expect("COLON", "':'")
                dom = self.parse_domain()
                self.expect("LPAREN", "'('")
                params = self.parse_type_list() if self.peek().kind != "RPAREN" else []
                self.expect("RPAREN", "')'")
                self.expect("ARROW", "'->'")
                ret = self.parse_type()
                self.expect("SEMI", "';'")
                deps["units"].append({"ref": ref.value, "domain": dom, "params": params, "returns": ret})
            elif tok.kind == "KW_PKG":
                self.advance()
                ref = self.expect("STRING", "PKG_SYMBOL")
                if not PKG_SYMBOL_RE.match(ref.value):
                    raise YAANLParseError(f"Invalid PKG_SYMBOL {ref.value!r}", ref.line, ref.col, self.current_unit_id)
                self.expect("COLON", "':'")
                dom = self.parse_domain()
                self.expect("LPAREN", "'('")
                params = self.parse_type_list() if self.peek().kind != "RPAREN" else []
                self.expect("RPAREN", "')'")
                self.expect("ARROW", "'->'")
                ret = self.parse_type()
                self.expect("SEMI", "';'")
                deps["packages"].append({"ref": ref.value, "domain": dom, "params": params, "returns": ret})
            elif tok.kind == "KW_CARRIER":
                self.advance()
                name = self.expect("STRING", "carrier name")
                self.expect("COLON", "':'")
                ct = self.parse_type()
                if ct["base"] != "CarrierRef":
                    raise YAANLParseError("Expected CarrierRef<In, Out>", tok.line, tok.col, self.current_unit_id)
                self.expect("SEMI", "';'")
                deps["carriers"].append({"name": name.value, "type": ct})
            elif tok.kind == "KW_MEM":
                self.advance()
                name = self.expect("STRING", "memory handle name")
                self.expect("COLON", "':'")
                mt = self.parse_type()
                if mt["base"] != "MemHandle":
                    raise YAANLParseError("Expected MemHandle<Trait, T>", tok.line, tok.col, self.current_unit_id)
                self.expect("SEMI", "';'")
                deps["memories"].append({"name": name.value, "type": mt})
            elif tok.kind == "KW_TOOL":
                self.advance()
                name = self.expect("STRING", "tool name")
                self.expect("COLON", "':'")
                tt = self.parse_type()
                if tt["base"] != "ToolRef":
                    raise YAANLParseError("Expected ToolRef<In, Out>", tok.line, tok.col, self.current_unit_id)
                self.expect("SEMI", "';'")
                deps["tools"].append({"name": name.value, "type": tt})
            else:
                raise YAANLParseError(
                    f"Unexpected token in deps block: {tok.value!r}",
                    tok.line,
                    tok.col,
                    self.current_unit_id,
                )
        self.expect("RBRACE", "'}'")
        return deps

    # ---------- Types Block ----------

    def parse_types(self) -> list[dict[str, Any]]:
        self.expect("KW_TYPES", "'types'")
        self.expect("LBRACE", "'{'")
        decls: list[dict[str, Any]] = []
        while self.peek().kind != "RBRACE":
            tok = self.peek()
            if tok.kind == "KW_RECORD":
                self.advance()
                name = self.expect("IDENT", "record type name").value
                self.expect("LBRACE", "'{'")
                fields: list[dict[str, Any]] = []
                while self.peek().kind != "RBRACE":
                    fname = self.expect_ident_like("field name").value
                    self.expect("COLON", "':'")
                    ftype = self.parse_type()
                    fields.append({"name": fname, "type": ftype})
                    if self.peek().kind == "COMMA":
                        self.advance()
                    else:
                        break
                self.expect("RBRACE", "'}'")
                self.expect("SEMI", "';'")
                decls.append({"kind": "record", "name": name, "fields": fields})
            elif tok.kind == "KW_SUM":
                self.advance()
                name = self.expect("IDENT", "sum type name").value
                self.expect("LBRACKET", "'['")
                variants: list[dict[str, Any]] = []
                while True:
                    vname = self.expect("IDENT", "variant name").value
                    payload = None
                    if self.peek().kind == "LPAREN":
                        self.advance()
                        payload = self.parse_type()
                        self.expect("RPAREN", "')'")
                    variants.append({"tag": vname, "payload": payload})
                    if self.peek().kind == "PIPE":
                        self.advance()
                    else:
                        break
                self.expect("RBRACKET", "']'")
                self.expect("SEMI", "';'")
                decls.append({"kind": "sum", "name": name, "variants": variants})
            else:
                raise YAANLParseError(
                    f"Expected 'record' or 'sum' in types block, got {tok.value!r}",
                    tok.line,
                    tok.col,
                    self.current_unit_id,
                )
        self.expect("RBRACE", "'}'")
        return decls

    # ---------- Spec Block ----------

    def parse_spec(self) -> dict[str, Any]:
        self.expect("KW_SPEC", "'spec'")
        self.expect("LBRACE", "'{'")
        inputs: list[dict[str, Any]] = []
        outputs: list[dict[str, Any]] = []
        pre: list[dict[str, Any]] = []
        post: list[dict[str, Any]] = []
        raises: list[str] = []

        while self.peek().kind != "RBRACE":
            tok = self.peek()
            if tok.kind == "KW_IN":
                self.advance()
                name = self.expect_ident_like("input parameter name").value
                self.expect("COLON", "':'")
                typ = self.parse_type()
                self.expect("SEMI", "';'")
                inputs.append({"name": name, "type": typ})
            elif tok.kind == "KW_OUT":
                self.advance()
                name = self.expect_ident_like("output parameter name").value
                self.expect("COLON", "':'")
                typ = self.parse_type()
                self.expect("SEMI", "';'")
                outputs.append({"name": name, "type": typ})
            elif tok.kind == "KW_PRE":
                self.advance()
                cid = self.expect("CONTRACT_ID", "CONTRACT_ID (c_...)").value
                self.expect("COLON", "':'")
                self.expect("LPAREN", "'('")
                expr = self.parse_pred()
                self.expect("RPAREN", "')'")
                self.expect("SEMI", "';'")
                pre.append({"id": cid, "expr": expr})
            elif tok.kind == "KW_POST":
                self.advance()
                cid = self.expect("CONTRACT_ID", "CONTRACT_ID (c_...)").value
                self.expect("COLON", "':'")
                self.expect("LPAREN", "'('")
                expr = self.parse_pred()
                self.expect("RPAREN", "')'")
                self.expect("SEMI", "';'")
                post.append({"id": cid, "expr": expr})
            elif tok.kind == "KW_RAISES":
                self.advance()
                self.expect("LBRACKET", "'['")
                if self.peek().kind != "RBRACKET":
                    raises.extend(self.parse_exc_list())
                self.expect("RBRACKET", "']'")
                self.expect("SEMI", "';'")
            else:
                raise YAANLParseError(
                    f"Unexpected token in spec block: {tok.value!r}",
                    tok.line,
                    tok.col,
                    self.current_unit_id,
                )
        self.expect("RBRACE", "'}'")
        if not outputs:
            tok = self.peek()
            raise YAANLParseError("Spec block must declare at least one 'out' parameter", tok.line, tok.col, self.current_unit_id)
        return {"inputs": inputs, "outputs": outputs, "pre": pre, "post": post, "raises": raises}

    def parse_exc_list(self) -> list[str]:
        excs = [self.expect("IDENT", "exception type name").value]
        while self.peek().kind == "COMMA":
            self.advance()
            excs.append(self.expect("IDENT", "exception type name").value)
        return excs

    # ---------- Dual Advisory Comments ----------

    def parse_ai_hint(self) -> dict[str, str]:
        self.expect("AT_AI_HINT", "'@ai-hint'")
        self.expect("LBRACE", "'{'")
        entries: dict[str, str] = {}
        while self.peek().kind != "RBRACE":
            key = self.expect_ident_like("hint key").value
            self.expect("COLON", "':'")
            val = self.expect("STRING", "hint string value").value
            self.expect("SEMI", "';'")
            entries[key] = val
        self.expect("RBRACE", "'}'")
        return entries

    def parse_human_doc(self) -> str:
        self.expect("AT_DOC", "'@doc'")
        return self.expect("STRING", "@doc string").value

    # ---------- Types & Predicates ----------

    def parse_type(self) -> dict[str, Any]:
        base = self.parse_base_type()
        refinement = None
        if self.peek().kind == "KW_WHERE":
            self.advance()
            self.expect("LPAREN", "'('")
            refinement = self.parse_pred()
            self.expect("RPAREN", "')'")
        if refinement is not None:
            base["where"] = refinement
        return base

    def parse_base_type(self) -> dict[str, Any]:
        tok = self.expect("IDENT", "type name")
        name = tok.value
        if name == "MemHandle":
            self.expect("LT", "'<'")
            trait = self.expect("IDENT", "MemTrait identifier").value
            self.expect("COMMA", "','")
            val_type = self.parse_type()
            self.expect("GT", "'>'")
            return {"base": "MemHandle", "trait": trait, "args": [val_type]}
        if name in GENERIC_1_TYPES:
            self.expect("LT", "'<'")
            arg = self.parse_type()
            self.expect("GT", "'>'")
            return {"base": name, "args": [arg]}
        if name in GENERIC_2_TYPES:
            self.expect("LT", "'<'")
            a1 = self.parse_type()
            self.expect("COMMA", "','")
            a2 = self.parse_type()
            self.expect("GT", "'>'")
            return {"base": name, "args": [a1, a2]}
        return {"base": name}

    def parse_type_list(self) -> list[dict[str, Any]]:
        types = [self.parse_type()]
        while self.peek().kind == "COMMA":
            self.advance()
            types.append(self.parse_type())
        return types

    def parse_pred(self) -> dict[str, Any]:
        left = self.parse_pred_or()
        if self.peek().kind == "FAT_ARROW":
            self.advance()
            right = self.parse_pred_or()
            return {"op": "=>", "left": left, "right": right}
        return left

    def parse_pred_or(self) -> dict[str, Any]:
        node = self.parse_pred_and()
        while self.peek().kind == "OROR":
            self.advance()
            right = self.parse_pred_and()
            node = {"op": "||", "left": node, "right": right}
        return node

    def parse_pred_and(self) -> dict[str, Any]:
        node = self.parse_pred_not()
        while self.peek().kind == "ANDAND":
            self.advance()
            right = self.parse_pred_not()
            node = {"op": "&&", "left": node, "right": right}
        return node

    def parse_pred_not(self) -> dict[str, Any]:
        if self.peek().kind == "BANG":
            self.advance()
            return {"op": "!", "operand": self.parse_pred_not()}
        return self.parse_pred_cmp()

    def parse_pred_cmp(self) -> dict[str, Any]:
        left = self.parse_pred_add()
        if self.peek().kind in ("EQEQ", "NEQ", "LT", "LE", "GT", "GE"):
            op = self.advance().value
            right = self.parse_pred_add()
            return {"op": op, "left": left, "right": right}
        return left

    def parse_pred_add(self) -> dict[str, Any]:
        node = self.parse_pred_mul()
        while self.peek().kind in ("PLUS", "MINUS"):
            op = self.advance().value
            right = self.parse_pred_mul()
            node = {"op": op, "left": node, "right": right}
        return node

    def parse_pred_mul(self) -> dict[str, Any]:
        node = self.parse_pred_atom()
        while self.peek().kind == "STAR":
            self.advance()
            right = self.parse_pred_atom()
            node = {"op": "*", "left": node, "right": right}
        return node

    def parse_pred_atom(self) -> dict[str, Any]:
        tok = self.peek()
        if tok.kind == "KW_FORALL":
            self.advance()
            var = self.expect("IDENT", "quantifier variable").value
            self.expect("KW_IN", "'in'")
            lo = self.parse_signed_int()
            self.expect("DOTDOT", "'..'")
            hi = self.parse_signed_int()
            self.expect("COLON", "':'")
            self.expect("LPAREN", "'('")
            body = self.parse_pred()
            self.expect("RPAREN", "')'")
            return {"op": "forall", "var": var, "start": lo, "end": hi, "body": body}
        if tok.kind == "IDENT" and tok.value == "len" and self.peek(1).kind == "LPAREN":
            self.advance()
            self.advance()
            path = self.parse_path_expr()
            self.expect("RPAREN", "')'")
            return {"op": "len", "target": path}
        if tok.kind == "LPAREN":
            self.advance()
            expr = self.parse_pred()
            self.expect("RPAREN", "')'")
            return expr
        if tok.kind in ("INT64", "FLOAT64", "BOOL", "STRING", "MINUS"):
            return self.parse_literal()
        if tok.kind in ("NODE_ID", "IDENT"):
            return self.parse_path_expr()
        raise YAANLParseError(
            f"Unexpected token in predicate expression: {tok.value!r}",
            tok.line,
            tok.col,
            self.current_unit_id,
        )

    def parse_path_expr(self) -> dict[str, Any]:
        tok = self.peek()
        if tok.kind not in ("NODE_ID", "IDENT"):
            raise YAANLParseError(f"Expected path root, got {tok.value!r}", tok.line, tok.col, self.current_unit_id)
        parts = [self.advance().value]
        while self.peek().kind == "DOT":
            self.advance()
            parts.append(self.expect_ident_like("path field").value)
        return {"kind": "path", "parts": parts}

    def parse_signed_int(self) -> int:
        sign = 1
        if self.peek().kind == "MINUS":
            self.advance()
            sign = -1
        return sign * int(self.expect("INT64", "INT64").value)

    def parse_literal(self) -> dict[str, Any]:
        tok = self.peek()
        if tok.kind == "MINUS":
            self.advance()
            nt = self.peek()
            if nt.kind == "INT64":
                self.advance()
                return {"kind": "lit", "type": "Int64", "value": -int(nt.value)}
            if nt.kind == "FLOAT64":
                self.advance()
                return {"kind": "lit", "type": "Float64", "value": -float(nt.value)}
            raise YAANLParseError("Expected numeric literal after '-'", nt.line, nt.col, self.current_unit_id)
        if tok.kind == "INT64":
            self.advance()
            return {"kind": "lit", "type": "Int64", "value": int(tok.value)}
        if tok.kind == "FLOAT64":
            self.advance()
            return {"kind": "lit", "type": "Float64", "value": float(tok.value)}
        if tok.kind == "BOOL":
            self.advance()
            return {"kind": "lit", "type": "Bool", "value": tok.value == "true"}
        if tok.kind == "STRING":
            self.advance()
            return {"kind": "lit", "type": "Text", "value": tok.value}
        raise YAANLParseError(f"Expected literal, got {tok.value!r}", tok.line, tok.col, self.current_unit_id)

    # ---------- Impl Block & SSA ----------

    def parse_impl(self) -> dict[str, Any]:
        self.expect("KW_IMPL", "'impl'")
        return self.parse_block_body()

    def parse_block_body(self) -> dict[str, Any]:
        self.expect("LBRACE", "'{'")
        stmts: list[dict[str, Any]] = []
        while self.peek().kind not in ("KW_RETURN", "RBRACE"):
            stmts.append(self.parse_stmt())
        ret = self.parse_return_stmt()
        self.expect("RBRACE", "'}'")
        return {"stmts": stmts, "return": ret}

    def parse_stmt(self) -> dict[str, Any]:
        tok = self.peek()
        if tok.kind == "NODE_ID":
            nid = self.advance().value
            self.expect("COLON", "':'")
            typ = self.parse_type()
            self.expect("EQ", "'='")
            expr = self.parse_expr()
            self.expect("SEMI", "';'")
            return {"kind": "ssa", "id": nid, "type": typ, "expr": expr}
        if tok.kind == "KW_ASSERT":
            self.advance()
            cid = self.expect("CONTRACT_ID", "CONTRACT_ID (c_...)").value
            self.expect("COLON", "':'")
            self.expect("LPAREN", "'('")
            pred = self.parse_pred()
            self.expect("RPAREN", "')'")
            self.expect("KW_ELSE", "'else'")
            self.expect("KW_RAISE", "'raise'")
            exc = self.expect("IDENT", "exception type").value
            self.expect("LPAREN", "'('")
            arg = self.parse_atom() if self.peek().kind != "RPAREN" else None
            self.expect("RPAREN", "')'")
            self.expect("SEMI", "';'")
            return {"kind": "assert", "id": cid, "pred": pred, "exc": exc, "arg": arg}
        if tok.kind == "KW_RAISE":
            self.advance()
            exc = self.expect("IDENT", "exception type").value
            self.expect("LPAREN", "'('")
            arg = self.parse_atom() if self.peek().kind != "RPAREN" else None
            self.expect("RPAREN", "')'")
            self.expect("SEMI", "';'")
            return {"kind": "raise", "exc": exc, "arg": arg}
        raise YAANLParseError(
            f"Expected SSA binding (n1: ...), 'assert', or 'raise', got {tok.kind} ({tok.value!r})",
            tok.line,
            tok.col,
            self.current_unit_id,
        )

    def parse_return_stmt(self) -> dict[str, Any]:
        self.expect("KW_RETURN", "'return'")
        atom = self.parse_atom()
        self.expect("SEMI", "';'")
        return atom

    def parse_atom(self) -> dict[str, Any]:
        tok = self.peek()
        if tok.kind == "NODE_ID":
            return {"kind": "node", "id": self.advance().value}
        if tok.kind in ("INT64", "FLOAT64", "BOOL", "STRING", "MINUS"):
            return self.parse_literal()
        if tok.kind == "IDENT":
            name = self.advance().value
            if self.peek().kind == "DOT":
                self.advance()
                tag = self.expect("IDENT", "variant tag").value
                return {"kind": "enum", "type": name, "tag": tag}
            return {"kind": "var", "name": name}
        raise YAANLParseError(f"Expected atom, got {tok.kind} ({tok.value!r})", tok.line, tok.col, self.current_unit_id)

    def parse_atom_list(self) -> list[dict[str, Any]]:
        atoms = [self.parse_atom()]
        while self.peek().kind == "COMMA":
            self.advance()
            atoms.append(self.parse_atom())
        return atoms

    def parse_expr(self) -> dict[str, Any]:
        tok = self.peek()

        # PureOpExpr
        if tok.kind == "IDENT" and tok.value in PURE_OPS and self.peek(1).kind == "LPAREN":
            op = self.advance().value
            self.expect("LPAREN", "'('")
            args = self.parse_atom_list() if self.peek().kind != "RPAREN" else []
            self.expect("RPAREN", "')'")
            return {"op": "pure_op", "name": op, "args": args}

        # CallExpr
        if tok.kind == "KW_CALL":
            self.advance()
            ref_tok = self.expect("STRING", "UNIT_REF or PKG_SYMBOL")
            if UNIT_REF_RE.match(ref_tok.value):
                target_kind = "unit"
            elif PKG_SYMBOL_RE.match(ref_tok.value):
                target_kind = "pkg"
            else:
                raise YAANLParseError(
                    f"Invalid call target {ref_tok.value!r}; expected UNIT_REF or PKG_SYMBOL",
                    ref_tok.line,
                    ref_tok.col,
                    self.current_unit_id,
                )
            self.expect("LPAREN", "'('")
            args = self.parse_atom_list() if self.peek().kind != "RPAREN" else []
            self.expect("RPAREN", "')'")
            return {"op": "call", "target_kind": target_kind, "target": ref_tok.value, "args": args}

        # ConstructExpr: record / sum / seq
        if tok.kind == "KW_RECORD":
            self.advance()
            self.expect("DOT", "'.'")
            rname = self.expect("IDENT", "record type name").value
            self.expect("LBRACE", "'{'")
            fields: list[dict[str, Any]] = []
            while self.peek().kind != "RBRACE":
                fname = self.expect_ident_like("field name").value
                self.expect("COLON", "':'")
                fval = self.parse_atom()
                fields.append({"name": fname, "value": fval})
                if self.peek().kind == "COMMA":
                    self.advance()
                else:
                    break
            self.expect("RBRACE", "'}'")
            return {"op": "record", "type": rname, "fields": fields}

        if tok.kind == "KW_SUM":
            self.advance()
            self.expect("DOT", "'.'")
            sname = self.expect("IDENT", "sum type name").value
            self.expect("DOT", "'.'")
            tag = self.expect("IDENT", "variant tag").value
            self.expect("LPAREN", "'('")
            payload = self.parse_atom() if self.peek().kind != "RPAREN" else None
            self.expect("RPAREN", "')'")
            return {"op": "sum", "type": sname, "tag": tag, "payload": payload}

        if tok.kind == "KW_SEQ":
            self.advance()
            self.expect("LBRACKET", "'['")
            items = self.parse_atom_list() if self.peek().kind != "RBRACKET" else []
            self.expect("RBRACKET", "']'")
            return {"op": "seq", "items": items}

        # FieldExpr
        if tok.kind == "KW_FIELD":
            self.advance()
            self.expect("LPAREN", "'('")
            target = self.parse_atom()
            self.expect("COMMA", "','")
            fname = self.expect_ident_like("field name").value
            self.expect("RPAREN", "')'")
            return {"op": "field", "target": target, "field": fname}

        # MatchExpr
        if tok.kind == "KW_MATCH":
            self.advance()
            self.expect("LPAREN", "'('")
            scrutinee = self.parse_atom()
            self.expect("RPAREN", "')'")
            self.expect("LBRACE", "'{'")
            arms: list[dict[str, Any]] = []
            while self.peek().kind != "RBRACE":
                pat = self.parse_pattern()
                self.expect("FAT_ARROW", "'=>'")
                if self.peek().kind == "LBRACE":
                    body = {"kind": "block", "block": self.parse_block_body()}
                else:
                    atom = self.parse_atom()
                    self.expect("SEMI", "';'")
                    body = {"kind": "atom", "atom": atom}
                arms.append({"pattern": pat, "body": body})
            self.expect("RBRACE", "'}'")
            if not arms:
                raise YAANLParseError("match expression must have at least one arm", tok.line, tok.col, self.current_unit_id)
            return {"op": "match", "scrutinee": scrutinee, "arms": arms}

        # LoopExpr
        if tok.kind == "KW_LOOP":
            self.advance()
            self.expect("LPAREN", "'('")
            if self.peek().kind == "KW_MAX":
                self.advance()
                self.expect("COLON", "':'")
                max_iters = self.parse_signed_int()
                bound: dict[str, Any] = {"kind": "max", "value": max_iters}
            elif self.peek().kind == "KW_UNBOUNDED":
                self.advance()
                bound = {"kind": "unbounded"}
            else:
                bt = self.peek()
                raise YAANLParseError("Expected 'max: N' or 'unbounded'", bt.line, bt.col, self.current_unit_id)
            self.expect("RPAREN", "')'")
            self.expect("KW_INIT", "'init'")
            self.expect("LPAREN", "'('")
            acc_name = self.expect("IDENT", "loop accumulator name").value
            self.expect("COLON", "':'")
            acc_type = self.parse_type()
            self.expect("EQ", "'='")
            acc_init = self.parse_atom()
            self.expect("RPAREN", "')'")
            body = self.parse_block_body()
            return {
                "op": "loop",
                "bound": bound,
                "init": {"name": acc_name, "type": acc_type, "value": acc_init},
                "body": body,
            }

        # TryExpr
        if tok.kind == "KW_TRY":
            self.advance()
            body = self.parse_block_body()
            catches: list[dict[str, Any]] = []
            while self.peek().kind == "KW_CATCH":
                self.advance()
                self.expect("LPAREN", "'('")
                bind = self.expect("IDENT", "exception binding variable").value
                self.expect("COLON", "':'")
                excs = [self.expect("IDENT", "exception type").value]
                while self.peek().kind in ("PIPE", "COMMA"):
                    self.advance()
                    excs.append(self.expect("IDENT", "exception type").value)
                self.expect("RPAREN", "')'")
                cbody = self.parse_block_body()
                catches.append({"var": bind, "exceptions": excs, "body": cbody})
            if not catches:
                raise YAANLParseError("try expression requires at least one catch clause", tok.line, tok.col, self.current_unit_id)
            finally_stmts = None
            if self.peek().kind == "KW_FINALLY":
                self.advance()
                self.expect("LBRACE", "'{'")
                finally_stmts = []
                while self.peek().kind != "RBRACE":
                    finally_stmts.append(self.parse_stmt())
                self.expect("RBRACE", "'}'")
            return {"op": "try", "body": body, "catches": catches, "finally": finally_stmts}

        # AtomicExpr
        if tok.kind == "KW_ATOMIC":
            self.advance()
            self.expect("LPAREN", "'('")
            handles = [self.expect("STRING", "memory handle name").value]
            while self.peek().kind == "COMMA":
                self.advance()
                handles.append(self.expect("STRING", "memory handle name").value)
            self.expect("RPAREN", "')'")
            body = self.parse_block_body()
            on_abort = None
            if self.peek().kind == "KW_ON_ABORT":
                self.advance()
                self.expect("LPAREN", "'('")
                var = self.expect("IDENT", "abort exception variable").value
                self.expect("RPAREN", "')'")
                abody = self.parse_block_body()
                on_abort = {"var": var, "body": abody}
            return {"op": "atomic", "handles": handles, "body": body, "on_abort": on_abort}

        # ParExpr
        if tok.kind == "KW_PAR":
            self.advance()
            self.expect("LBRACE", "'{'")
            branches: list[dict[str, Any]] = []
            while self.peek().kind != "RBRACE":
                bname = self.expect("IDENT", "branch name").value
                self.expect("COLON", "':'")
                btype = self.parse_type()
                self.expect("EQ", "'='")
                bexpr = self.parse_expr()
                self.expect("SEMI", "';'")
                branches.append({"name": bname, "type": btype, "expr": bexpr})
            self.expect("RBRACE", "'}'")
            if not branches:
                raise YAANLParseError("par expression must have at least one branch", tok.line, tok.col, self.current_unit_id)
            self.expect("KW_JOIN", "'join'")
            self.expect("LPAREN", "'('")
            join_vars = [self.expect("IDENT", "branch name").value]
            while self.peek().kind == "COMMA":
                self.advance()
                join_vars.append(self.expect("IDENT", "branch name").value)
            self.expect("RPAREN", "')'")
            self.expect("FAT_ARROW", "'=>'")
            join_expr = self.parse_expr()
            return {"op": "par", "branches": branches, "join_vars": join_vars, "join_expr": join_expr}

        # InferExpr
        if tok.kind == "KW_INFER":
            self.advance()
            self.expect("DOT", "'.'")
            mode_tok = self.peek()
            if mode_tok.kind not in ("KW_SEEDED", "KW_SAMPLE"):
                raise YAANLParseError("Expected 'seeded' or 'sample' after 'infer.'", mode_tok.line, mode_tok.col, self.current_unit_id)
            mode = self.advance().value
            self.expect("LPAREN", "'('")
            named_args = self.parse_named_args()
            self.expect("RPAREN", "')'")
            return {"op": "infer", "mode": mode, "args": named_args}

        # SeamExpr
        if tok.kind == "KW_SEAM":
            self.advance()
            sid = self.expect("STRING", "SEAM_ID (\"s_...\")")
            if not SEAM_ID_RE.match(sid.value):
                raise YAANLParseError(f"Invalid SEAM_ID {sid.value!r}", sid.line, sid.col, self.current_unit_id)
            self.expect("LPAREN", "'('")
            frame = self.parse_atom()
            self.expect("COMMA", "','")
            self.expect("KW_MODE", "'mode'")
            self.expect("COLON", "':'")
            smode = self.expect("IDENT", "SeamMode").value
            if smode not in SEAM_MODES:
                raise YAANLParseError(
                    f"Invalid SeamMode {smode!r}; expected one of {sorted(SEAM_MODES)}",
                    tok.line,
                    tok.col,
                    self.current_unit_id,
                )
            self.expect("RPAREN", "')'")
            return {"op": "seam", "seam_id": sid.value, "frame": frame, "mode": smode}

        # FrameOpExpr: frame.value(atom) | tool.project(atom, "tool")
        if tok.kind == "KW_FRAME":
            self.advance()
            self.expect("DOT", "'.'")
            self.expect("KW_VALUE", "'value'")
            self.expect("LPAREN", "'('")
            frame = self.parse_atom()
            self.expect("RPAREN", "')'")
            return {"op": "frame.value", "frame": frame}

        if tok.kind == "KW_TOOL":
            self.advance()
            self.expect("DOT", "'.'")
            self.expect("KW_PROJECT", "'project'")
            self.expect("LPAREN", "'('")
            frame = self.parse_atom()
            self.expect("COMMA", "','")
            tool_name = self.expect("STRING", "projector tool name").value
            self.expect("RPAREN", "')'")
            return {"op": "tool.project", "frame": frame, "tool": tool_name}

        # MemOpExpr: mem.<verb>("handle", ...)
        if tok.kind == "KW_MEM":
            self.advance()
            self.expect("DOT", "'.'")
            verb_tok = self.expect("IDENT", "memory verb")
            if verb_tok.value not in MEM_VERBS:
                raise YAANLParseError(
                    f"Invalid memory verb {verb_tok.value!r}; expected one of {sorted(MEM_VERBS)}",
                    verb_tok.line,
                    verb_tok.col,
                    self.current_unit_id,
                )
            self.expect("LPAREN", "'('")
            handle = self.expect("STRING", "memory handle name").value
            args: list[dict[str, Any]] = []
            while self.peek().kind == "COMMA":
                self.advance()
                args.append(self.parse_atom())
            self.expect("RPAREN", "')'")
            return {"op": "mem", "verb": verb_tok.value, "handle": handle, "args": args}

        raise YAANLParseError(
            f"Unexpected expression starting with {tok.kind} ({tok.value!r})",
            tok.line,
            tok.col,
            self.current_unit_id,
        )

    def parse_pattern(self) -> dict[str, Any]:
        tok = self.peek()
        if tok.kind == "IDENT" and tok.value == "_":
            self.advance()
            return {"kind": "wildcard"}
        if tok.kind in ("INT64", "FLOAT64", "BOOL", "STRING", "MINUS"):
            return self.parse_literal()
        if tok.kind == "IDENT":
            name = self.advance().value
            if self.peek().kind == "DOT":
                self.advance()
                tag = self.expect("IDENT", "variant tag").value
                return {"kind": "enum", "type": name, "tag": tag}
            if self.peek().kind == "LPAREN":
                self.advance()
                bind = self.expect("IDENT", "binding variable").value
                self.expect("RPAREN", "')'")
                return {"kind": "variant_bind", "tag": name, "var": bind}
            return {"kind": "var", "name": name}
        raise YAANLParseError(f"Expected match pattern, got {tok.value!r}", tok.line, tok.col, self.current_unit_id)

    def parse_named_args(self) -> list[dict[str, Any]]:
        args: list[dict[str, Any]] = []
        while self.peek().kind != "RPAREN":
            name = self.expect_ident_like("argument name").value
            self.expect("COLON", "':'")
            val = self.parse_atom()
            args.append({"name": name, "value": val})
            if self.peek().kind == "COMMA":
                self.advance()
            else:
                break
        return args


def parse_source(source: str) -> list[dict[str, Any]]:
    """Parse one or more YAANL units from source text into Canonical IR (yaanl.ir/v1)."""
    tokens = tokenize(source)
    return Parser(tokens).parse_program()


def parse_unit(source: str) -> dict[str, Any]:
    """Parse a single YAANL unit from source text into Canonical IR (yaanl.ir/v1)."""
    units = parse_source(source)
    if len(units) != 1:
        raise YAANLParseError(f"Expected exactly 1 unit, found {len(units)}", 1, 1)
    return units[0]
