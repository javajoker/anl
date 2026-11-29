"""
YAANL Static Verifier: SSA, Strong Types, Domain Lattice, Purity Tiers,
Open 4-Axis MemTrait Atomicity Check, and Built-in Decidable Contract Prover (RFC-0002 v1.2, RFC-0004).
Status: PROTOTYPE (subject to rewrite).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from .diagnostics import DiagnosticPacket

DOMAIN_RANK = {"pure": 0, "effect": 1, "stochastic": 2}
PRIM_TYPES = {"Bool", "Int64", "Float64", "Bytes", "Text", "Unit"}
BUILTIN_EXCEPTIONS = {
    "ContractViolation",
    "HallucinationDrift",
    "BoundExceeded",
    "CarrierFailure",
    "ExternalEffectError",
}


@dataclass(frozen=True)
class MemoryTraitProfile:
    """Open 4-Axis Memory Capability Profile (RFC-0004 Section 1)."""

    name: str
    fidelity: str  # "Lossless" | "BoundedLossy" | "LatentOpaque"
    representation: str  # "Symbolic" | "IndexGraph" | "TensorParametric"
    mutability: str  # "AppendOnly" | "VersionedMVCC" | "BoundedEvicting" | "TemporalDecaying"
    atomicity: str  # "AtomicRollback" | "Compensable" | "CRDTConvergent"


DEFAULT_MEMORY_TRAITS: dict[str, MemoryTraitProfile] = {
    "ExactStore": MemoryTraitProfile("ExactStore", "Lossless", "Symbolic", "VersionedMVCC", "AtomicRollback"),
    "TraceLog": MemoryTraitProfile("TraceLog", "Lossless", "Symbolic", "AppendOnly", "AtomicRollback"),
    "WorkingBuffer": MemoryTraitProfile("WorkingBuffer", "Lossless", "Symbolic", "BoundedEvicting", "AtomicRollback"),
    "SemanticMemory": MemoryTraitProfile("SemanticMemory", "BoundedLossy", "IndexGraph", "VersionedMVCC", "Compensable"),
    "GraphMemory": MemoryTraitProfile("GraphMemory", "BoundedLossy", "IndexGraph", "VersionedMVCC", "Compensable"),
    "LatentMemory": MemoryTraitProfile("LatentMemory", "LatentOpaque", "TensorParametric", "VersionedMVCC", "AtomicRollback"),
}


class SMTBackend(Protocol):
    """Pluggable SMT backend interface (e.g., Z3 adapter or built-in bounded prover)."""

    def verify_contracts(
        self,
        ir_unit: dict[str, Any],
        node_deps: dict[str, set[str]],
    ) -> list[DiagnosticPacket]: ...


@dataclass
class VerificationReport:
    unit_id: str
    passed: bool
    termination_verified: bool
    diagnostics: list[DiagnosticPacket] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "unit_id": self.unit_id,
            "status": "PASSED" if self.passed else "FAILED",
            "termination_verified": self.termination_verified,
            "diagnostics": [d.to_dict() for d in self.diagnostics],
        }


def _strip_refinement(typ: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {"base": typ["base"]}
    if "trait" in typ:
        out["trait"] = typ["trait"]
    if "args" in typ:
        out["args"] = [_strip_refinement(a) for a in typ["args"]]
    return out


def _types_equal(t1: dict[str, Any], t2: dict[str, Any]) -> bool:
    return _strip_refinement(t1) == _strip_refinement(t2)


def _fmt_type_short(typ: dict[str, Any]) -> str:
    b = typ["base"]
    if b == "MemHandle":
        return f"MemHandle<{typ['trait']}, {_fmt_type_short(typ['args'][0])}>"
    if typ.get("args"):
        return f"{b}<{', '.join(_fmt_type_short(a) for a in typ['args'])}>"
    return b


def _collect_atom_nodes(atom: dict[str, Any], out: set[str]) -> None:
    if atom["kind"] == "node":
        out.add(atom["id"])


def _collect_expr_nodes(expr: dict[str, Any], out: set[str]) -> None:
    op = expr["op"]
    if op in ("pure_op", "call", "mem"):
        for a in expr.get("args", []):
            _collect_atom_nodes(a, out)
    elif op == "record":
        for f in expr["fields"]:
            _collect_atom_nodes(f["value"], out)
    elif op == "sum" and expr.get("payload"):
        _collect_atom_nodes(expr["payload"], out)
    elif op == "seq":
        for a in expr["items"]:
            _collect_atom_nodes(a, out)
    elif op == "field":
        _collect_atom_nodes(expr["target"], out)
    elif op == "match":
        _collect_atom_nodes(expr["scrutinee"], out)
        for arm in expr["arms"]:
            b = arm["body"]
            if b["kind"] == "atom":
                _collect_atom_nodes(b["atom"], out)
            else:
                _collect_block_nodes(b["block"], out)
    elif op == "loop":
        _collect_atom_nodes(expr["init"]["value"], out)
        _collect_block_nodes(expr["body"], out)
    elif op == "try":
        _collect_block_nodes(expr["body"], out)
        for c in expr["catches"]:
            _collect_block_nodes(c["body"], out)
        if expr.get("finally"):
            for st in expr["finally"]:
                _collect_stmt_nodes(st, out)
    elif op == "atomic":
        _collect_block_nodes(expr["body"], out)
        if expr.get("on_abort"):
            _collect_block_nodes(expr["on_abort"]["body"], out)
    elif op == "par":
        for br in expr["branches"]:
            _collect_expr_nodes(br["expr"], out)
        _collect_expr_nodes(expr["join_expr"], out)
    elif op == "infer":
        for a in expr["args"]:
            _collect_atom_nodes(a["value"], out)
    elif op in ("seam", "frame.value", "tool.project"):
        _collect_atom_nodes(expr["frame"], out)


def _collect_stmt_nodes(stmt: dict[str, Any], out: set[str]) -> None:
    if stmt["kind"] == "ssa":
        _collect_expr_nodes(stmt["expr"], out)
    elif stmt["kind"] == "assert":
        _collect_pred_nodes(stmt["pred"], out)
        if stmt.get("arg"):
            _collect_atom_nodes(stmt["arg"], out)
    elif stmt["kind"] == "raise" and stmt.get("arg"):
        _collect_atom_nodes(stmt["arg"], out)


def _collect_pred_nodes(pred: dict[str, Any], out: set[str]) -> None:
    if pred.get("kind") == "path":
        root = pred["parts"][0]
        if root.startswith("n") and root[1:].isdigit():
            out.add(root)
        return
    if pred.get("kind") == "lit":
        return
    op = pred["op"]
    if op == "!":
        _collect_pred_nodes(pred["operand"], out)
    elif op == "len":
        _collect_pred_nodes(pred["target"], out)
    elif op == "forall":
        _collect_pred_nodes(pred["body"], out)
    else:
        _collect_pred_nodes(pred["left"], out)
        _collect_pred_nodes(pred["right"], out)


def _collect_block_nodes(block: dict[str, Any], out: set[str]) -> None:
    for st in block["stmts"]:
        _collect_stmt_nodes(st, out)
    _collect_atom_nodes(block["return"], out)


class BuiltinBoundedProver:
    """
    Zero-dependency decidable contract prover for Phase 1 prototype.
    Symbolically / systematically probes pure scalar units over boundary & grid domains
    to detect Spec unsatisfiability (E_SPEC_UNSAT) and postcondition counterexamples
    (E_POSTCONDITION_UNPROVEN) with exact minimal dependency slices.
    """

    def verify_contracts(
        self,
        ir_unit: dict[str, Any],
        node_deps: dict[str, set[str]],
    ) -> list[DiagnosticPacket]:
        if ir_unit["domain"] != "pure":
            return []

        spec = ir_unit["spec"]
        inputs = spec["inputs"]
        outputs = spec["outputs"]
        if len(outputs) != 1:
            return []

        # Only probe scalar primitive inputs (Bool, Int64, Float64) in built-in prover
        for inp in inputs:
            if inp["type"]["base"] not in ("Bool", "Int64", "Float64"):
                return []

        sample_grids: list[list[Any]] = []
        for inp in inputs:
            b = inp["type"]["base"]
            if b == "Bool":
                sample_grids.append([False, True])
            elif b == "Int64":
                sample_grids.append([-10, -1, 0, 1, 2, 10, 100])
            elif b == "Float64":
                sample_grids.append([-10.0, -0.5, 0.0, 0.01, 1.0, 10.0, 100.0])

        import itertools

        valid_cases = 0
        out_name = outputs[0]["name"]
        out_where = outputs[0]["type"].get("where")
        ret_atom = ir_unit["impl"]["return"]
        ret_node = ret_atom["id"] if ret_atom["kind"] == "node" else None

        for combo in itertools.product(*sample_grids):
            env: dict[str, Any] = {inp["name"]: val for inp, val in zip(inputs, combo)}

            # Check input where refinements & pre conditions
            in_ok = True
            for inp in inputs:
                w = inp["type"].get("where")
                if w is not None and not self._eval_pred(w, env):
                    in_ok = False
                    break
            if not in_ok:
                continue
            for pre in spec.get("pre", []):
                if not self._eval_pred(pre["expr"], env):
                    in_ok = False
                    break
            if not in_ok:
                continue

            valid_cases += 1

            # Execute deterministic pure SSA impl
            try:
                out_val, trace_env = self._eval_block(ir_unit["impl"], dict(env))
            except _ProverUnsupported:
                return []
            except _RuntimeRaise:
                continue

            post_env = dict(trace_env)
            post_env[out_name] = out_val

            # Check out where refinement
            if out_where is not None and not self._eval_pred(out_where, post_env):
                sl = self._backward_slice(ret_node, node_deps)
                return [
                    DiagnosticPacket(
                        phase="smt_verify",
                        unit_id=ir_unit["unit_id"],
                        error_code="E_OUTPUT_REFINEMENT_UNPROVEN",
                        message=f"Output refinement for '{out_name}' violated by counterexample",
                        contract_id=f"out_{out_name}_where",
                        culprit_nodes=[ret_node] if ret_node else [],
                        counterexample={**env, out_name: out_val},
                        minimal_dep_slice=sl,
                    )
                ]

            # Check post contracts
            for post in spec.get("post", []):
                if not self._eval_pred(post["expr"], post_env):
                    sl = self._backward_slice(ret_node, node_deps)
                    return [
                        DiagnosticPacket(
                            phase="smt_verify",
                            unit_id=ir_unit["unit_id"],
                            error_code="E_POSTCONDITION_UNPROVEN",
                            message=f"Postcondition '{post['id']}' violated by counterexample",
                            contract_id=post["id"],
                            culprit_nodes=[ret_node] if ret_node else [],
                            counterexample={**env, out_name: out_val},
                            minimal_dep_slice=sl,
                        )
                    ]

        if inputs and valid_cases == 0:
            return [
                DiagnosticPacket(
                    phase="smt_verify",
                    unit_id=ir_unit["unit_id"],
                    error_code="E_SPEC_UNSAT",
                    message="Specification input refinements and preconditions appear unsatisfiable (0 valid models found)",
                    contract_id=spec["pre"][0]["id"] if spec.get("pre") else None,
                )
            ]
        return []

    def _backward_slice(self, root: str | None, node_deps: dict[str, set[str]]) -> list[str]:
        if root is None:
            return []
        visited: set[str] = set()
        stack = [root]
        while stack:
            cur = stack.pop()
            if cur in visited:
                continue
            visited.add(cur)
            for dep in node_deps.get(cur, set()):
                if dep not in visited:
                    stack.append(dep)
        return sorted(visited, key=lambda x: int(x[1:]) if x.startswith("n") and x[1:].isdigit() else 0)

    def _eval_pred(self, pred: dict[str, Any], env: dict[str, Any]) -> Any:
        kind = pred.get("kind")
        if kind == "lit":
            return pred["value"]
        if kind == "path":
            cur = env[pred["parts"][0]]
            for p in pred["parts"][1:]:
                cur = cur[p]
            return cur
        op = pred["op"]
        if op == "!":
            return not bool(self._eval_pred(pred["operand"], env))
        if op == "len":
            return len(self._eval_pred(pred["target"], env))
        if op == "forall":
            for i in range(pred["start"], pred["end"]):
                sub = dict(env)
                sub[pred["var"]] = i
                if not self._eval_pred(pred["body"], sub):
                    return False
            return True
        if op == "=>":
            return (not bool(self._eval_pred(pred["left"], env))) or bool(self._eval_pred(pred["right"], env))
        if op == "||":
            return bool(self._eval_pred(pred["left"], env)) or bool(self._eval_pred(pred["right"], env))
        if op == "&&":
            return bool(self._eval_pred(pred["left"], env)) and bool(self._eval_pred(pred["right"], env))

        l = self._eval_pred(pred["left"], env)
        r = self._eval_pred(pred["right"], env)
        if op == "==":
            return l == r
        if op == "!=":
            return l != r
        if op == "<":
            return l < r
        if op == "<=":
            return l <= r
        if op == ">":
            return l > r
        if op == ">=":
            return l >= r
        if op == "+":
            return l + r
        if op == "-":
            return l - r
        if op == "*":
            return l * r
        raise _ProverUnsupported()

    def _eval_atom(self, atom: dict[str, Any], env: dict[str, Any]) -> Any:
        k = atom["kind"]
        if k == "lit":
            return atom["value"]
        if k == "node":
            return env[atom["id"]]
        if k == "var":
            return env[atom["name"]]
        if k == "enum":
            return f"{atom['type']}.{atom['tag']}"
        raise _ProverUnsupported()

    def _eval_block(self, block: dict[str, Any], env: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
        local = dict(env)
        for st in block["stmts"]:
            if st["kind"] == "ssa":
                local[st["id"]] = self._eval_expr(st["expr"], local)
            elif st["kind"] == "assert":
                if not self._eval_pred(st["pred"], local):
                    raise _RuntimeRaise(st["exc"])
            elif st["kind"] == "raise":
                raise _RuntimeRaise(st["exc"])
        return self._eval_atom(block["return"], local), local

    def _eval_expr(self, expr: dict[str, Any], env: dict[str, Any]) -> Any:
        op = expr["op"]
        if op == "pure_op":
            name = expr["name"]
            args = [self._eval_atom(a, env) for a in expr["args"]]
            if name == "const":
                return args[0]
            if name == "add":
                return args[0] + args[1]
            if name == "sub":
                return args[0] - args[1]
            if name == "mul":
                return args[0] * args[1]
            if name == "div":
                if args[1] == 0:
                    raise _RuntimeRaise("ContractViolation")
                return args[0] // args[1] if isinstance(args[0], int) else args[0] / args[1]
            if name == "mod":
                if args[1] == 0:
                    raise _RuntimeRaise("ContractViolation")
                return args[0] % args[1]
            if name == "neg":
                return -args[0]
            if name == "eq":
                return args[0] == args[1]
            if name == "ne":
                return args[0] != args[1]
            if name == "lt":
                return args[0] < args[1]
            if name == "le":
                return args[0] <= args[1]
            if name == "gt":
                return args[0] > args[1]
            if name == "ge":
                return args[0] >= args[1]
            if name == "and":
                return bool(args[0]) and bool(args[1])
            if name == "or":
                return bool(args[0]) or bool(args[1])
            if name == "not":
                return not bool(args[0])
            if name == "len":
                return len(args[0])
            if name == "concat":
                return str(args[0]) + str(args[1])
            raise _ProverUnsupported()
        if op == "match":
            val = self._eval_atom(expr["scrutinee"], env)
            for arm in expr["arms"]:
                pat = arm["pattern"]
                matched = False
                if pat["kind"] == "wildcard":
                    matched = True
                elif pat["kind"] == "lit" and pat["value"] == val:
                    matched = True
                elif pat["kind"] == "enum" and f"{pat['type']}.{pat['tag']}" == val:
                    matched = True
                if matched:
                    b = arm["body"]
                    if b["kind"] == "atom":
                        return self._eval_atom(b["atom"], env)
                    res, _ = self._eval_block(b["block"], env)
                    return res
            raise _ProverUnsupported()
        if op == "record":
            return {f["name"]: self._eval_atom(f["value"], env) for f in expr["fields"]}
        if op == "field":
            return self._eval_atom(expr["target"], env)[expr["field"]]
        raise _ProverUnsupported()


class _ProverUnsupported(Exception):
    pass


class _RuntimeRaise(Exception):
    pass


class StaticChecker:
    def __init__(
        self,
        ir_unit: dict[str, Any],
        memory_traits: dict[str, MemoryTraitProfile] | None = None,
        smt_backend: SMTBackend | None = None,
    ) -> None:
        self.unit = ir_unit
        self.unit_id = ir_unit["unit_id"]
        self.domain = ir_unit["domain"]
        self.tier = ir_unit["tier"]
        self.memory_traits = dict(DEFAULT_MEMORY_TRAITS)
        if memory_traits:
            self.memory_traits.update(memory_traits)
        self.smt_backend = smt_backend if smt_backend is not None else BuiltinBoundedProver()

        self.diagnostics: list[DiagnosticPacket] = []
        self.termination_verified = True
        self.defined_nodes: set[str] = set()
        self.node_deps: dict[str, set[str]] = {}

        # Symbol tables
        self.records: dict[str, dict[str, dict[str, Any]]] = {}
        self.sums: dict[str, dict[str, dict[str, Any] | None]] = {}
        self.dep_units: dict[str, dict[str, Any]] = {}
        self.dep_pkgs: dict[str, dict[str, Any]] = {}
        self.dep_carriers: dict[str, dict[str, Any]] = {}
        self.dep_memories: dict[str, dict[str, Any]] = {}
        self.dep_tools: dict[str, dict[str, Any]] = {}

        self._index_declarations()

    def _add_diag(
        self,
        phase: str,
        code: str,
        message: str,
        *,
        contract_id: str | None = None,
        culprit_nodes: list[str] | None = None,
    ) -> None:
        self.diagnostics.append(
            DiagnosticPacket(
                phase=phase,
                unit_id=self.unit_id,
                error_code=code,
                message=message,
                contract_id=contract_id,
                culprit_nodes=culprit_nodes or [],
            )
        )

    def _index_declarations(self) -> None:
        for td in self.unit.get("types", []):
            if td["kind"] == "record":
                self.records[td["name"]] = {f["name"]: f["type"] for f in td["fields"]}
            elif td["kind"] == "sum":
                self.sums[td["name"]] = {v["tag"]: v.get("payload") for v in td["variants"]}

        deps = self.unit.get("deps", {})
        for u in deps.get("units", []):
            self.dep_units[u["ref"]] = u
        for p in deps.get("packages", []):
            self.dep_pkgs[p["ref"]] = p
        for c in deps.get("carriers", []):
            self.dep_carriers[c["name"]] = c["type"]
        for m in deps.get("memories", []):
            self.dep_memories[m["name"]] = m["type"]
        for t in deps.get("tools", []):
            self.dep_tools[t["name"]] = t["type"]

    def check(self) -> VerificationReport:
        self._check_tier_rules()
        self._check_declared_types()

        base_env: dict[str, dict[str, Any]] = {}
        for inp in self.unit["spec"]["inputs"]:
            base_env[inp["name"]] = inp["type"]

        ret_type = self._check_block(self.unit["impl"], base_env, caught_excs=set())

        expected_out = self.unit["spec"]["outputs"][0]["type"]
        if ret_type is not None and not _types_equal(ret_type, expected_out):
            ret_atom = self.unit["impl"]["return"]
            culprits = [ret_atom["id"]] if ret_atom["kind"] == "node" else []
            self._add_diag(
                "type_check",
                "E_RETURN_TYPE_MISMATCH",
                f"Unit returns {_fmt_type_short(ret_type)}, expected {_fmt_type_short(expected_out)}",
                culprit_nodes=culprits,
            )

        # Only run SMT/contract verifier if static type/domain/memory checks passed
        if not self.diagnostics:
            self.diagnostics.extend(self.smt_backend.verify_contracts(self.unit, self.node_deps))

        return VerificationReport(
            unit_id=self.unit_id,
            passed=len(self.diagnostics) == 0,
            termination_verified=self.termination_verified,
            diagnostics=self.diagnostics,
        )

    def _check_tier_rules(self) -> None:
        if self.tier == "A":
            if self.domain != "pure":
                self._add_diag(
                    "domain_check",
                    "E_TIER_A_VIOLATION",
                    f"Tier A requires 'domain pure', found 'domain {self.domain}'",
                )
            if self.dep_carriers:
                self._add_diag(
                    "domain_check",
                    "E_TIER_A_VIOLATION",
                    "Tier A units cannot declare any carrier dependencies",
                )

    def _check_type_valid(self, typ: dict[str, Any], ctx: str) -> None:
        b = typ["base"]
        if b in PRIM_TYPES:
            return
        if b in ("Seq", "Option", "StateFrame", "Map", "CarrierRef", "ToolRef"):
            for a in typ.get("args", []):
                self._check_type_valid(a, ctx)
            return
        if b == "MemHandle":
            trait = typ.get("trait", "")
            if trait not in self.memory_traits:
                self._add_diag(
                    "memory_check",
                    "E_UNKNOWN_MEM_TRAIT",
                    f"Unknown memory trait '{trait}' in {ctx} (register via MemoryTraitProfile)",
                )
            for a in typ.get("args", []):
                self._check_type_valid(a, ctx)
            return
        if b not in self.records and b not in self.sums:
            self._add_diag("type_check", "E_UNKNOWN_TYPE", f"Unknown type '{b}' referenced in {ctx}")

    def _check_declared_types(self) -> None:
        for td in self.unit.get("types", []):
            if td["kind"] == "record":
                for f in td["fields"]:
                    self._check_type_valid(f["type"], f"record {td['name']}.{f['name']}")
            elif td["kind"] == "sum":
                for v in td["variants"]:
                    if v.get("payload"):
                        self._check_type_valid(v["payload"], f"sum {td['name']}.{v['tag']}")
        for mname, mtype in self.dep_memories.items():
            self._check_type_valid(mtype, f"mem '{mname}'")
        for inp in self.unit["spec"]["inputs"]:
            self._check_type_valid(inp["type"], f"spec.in {inp['name']}")
        for outp in self.unit["spec"]["outputs"]:
            self._check_type_valid(outp["type"], f"spec.out {outp['name']}")

    def _require_domain(self, min_domain: str, node_id: str, reason: str) -> None:
        if DOMAIN_RANK[self.domain] < DOMAIN_RANK[min_domain]:
            self._add_diag(
                "domain_check",
                "E_DOMAIN_VIOLATION",
                f"Operation ({reason}) requires domain '{min_domain}', but unit declares 'domain {self.domain}'",
                culprit_nodes=[node_id] if node_id else [],
            )

    def _resolve_atom(self, atom: dict[str, Any], env: dict[str, dict[str, Any]], node_id: str) -> dict[str, Any] | None:
        k = atom["kind"]
        if k == "lit":
            return {"base": atom["type"]}
        if k == "node":
            nid = atom["id"]
            if nid not in env:
                self._add_diag(
                    "type_check",
                    "E_SSA_UNDEFINED",
                    f"SSA node '{nid}' used before definition or out of scope",
                    culprit_nodes=[node_id] if node_id else [nid],
                )
                return None
            return env[nid]
        if k == "var":
            vname = atom["name"]
            if vname not in env:
                self._add_diag(
                    "type_check",
                    "E_VAR_UNDEFINED",
                    f"Identifier '{vname}' is not defined in scope",
                    culprit_nodes=[node_id] if node_id else [],
                )
                return None
            return env[vname]
        if k == "enum":
            sname, tag = atom["type"], atom["tag"]
            if sname not in self.sums:
                self._add_diag("type_check", "E_UNKNOWN_TYPE", f"Unknown sum type '{sname}'", culprit_nodes=[node_id] if node_id else [])
                return None
            if tag not in self.sums[sname]:
                self._add_diag("type_check", "E_UNKNOWN_VARIANT", f"Unknown variant '{sname}.{tag}'", culprit_nodes=[node_id] if node_id else [])
                return None
            return {"base": sname}
        return None

    def _check_block(
        self,
        block: dict[str, Any],
        outer_env: dict[str, dict[str, Any]],
        caught_excs: set[str],
    ) -> dict[str, Any] | None:
        env = dict(outer_env)
        for st in block["stmts"]:
            self._check_stmt(st, env, caught_excs)
        return self._resolve_atom(block["return"], env, node_id="")

    def _check_stmt(
        self,
        st: dict[str, Any],
        env: dict[str, dict[str, Any]],
        caught_excs: set[str],
    ) -> None:
        kind = st["kind"]
        if kind == "ssa":
            nid = st["id"]
            if nid in self.defined_nodes:
                self._add_diag(
                    "type_check",
                    "E_SSA_REDEFINITION",
                    f"SSA node '{nid}' cannot be defined more than once",
                    culprit_nodes=[nid],
                )
            self.defined_nodes.add(nid)
            declared_type = st["type"]
            self._check_type_valid(declared_type, f"node {nid}")

            deps: set[str] = set()
            _collect_expr_nodes(st["expr"], deps)
            self.node_deps[nid] = deps

            inferred = self._check_expr(st["expr"], declared_type, nid, env, caught_excs)
            if inferred is not None and not _types_equal(inferred, declared_type):
                self._add_diag(
                    "type_check",
                    "E_TYPE_MISMATCH",
                    f"Node '{nid}' declared as {_fmt_type_short(declared_type)}, but expression yields {_fmt_type_short(inferred)}",
                    culprit_nodes=[nid],
                )
            env[nid] = declared_type
        elif kind == "assert":
            self._check_pred_refs(st["pred"], env, st["id"])
            if st.get("arg"):
                self._resolve_atom(st["arg"], env, node_id="")
            self._check_exception_allowed(st["exc"], caught_excs, st["id"])
        elif kind == "raise":
            if st.get("arg"):
                self._resolve_atom(st["arg"], env, node_id="")
            self._check_exception_allowed(st["exc"], caught_excs, None)

    def _check_pred_refs(self, pred: dict[str, Any], env: dict[str, dict[str, Any]], cid: str) -> None:
        if pred.get("kind") == "path":
            root = pred["parts"][0]
            if root not in env and root not in self.sums:
                self._add_diag(
                    "type_check",
                    "E_PRED_UNBOUND_REF",
                    f"Predicate '{cid}' references undefined symbol '{root}'",
                    contract_id=cid,
                )
            return
        if pred.get("kind") == "lit":
            return
        op = pred["op"]
        if op == "!":
            self._check_pred_refs(pred["operand"], env, cid)
        elif op == "len":
            self._check_pred_refs(pred["target"], env, cid)
        elif op == "forall":
            sub = dict(env)
            sub[pred["var"]] = {"base": "Int64"}
            self._check_pred_refs(pred["body"], sub, cid)
        else:
            self._check_pred_refs(pred["left"], env, cid)
            self._check_pred_refs(pred["right"], env, cid)

    def _check_exception_allowed(self, exc: str, caught_excs: set[str], cid: str | None) -> None:
        declared = set(self.unit["spec"].get("raises", []))
        if exc not in caught_excs and exc not in declared:
            self._add_diag(
                "type_check",
                "E_UNDECLARED_EXCEPTION",
                f"Exception '{exc}' is neither caught nor declared in spec.raises",
                contract_id=cid,
            )

    def _check_expr(
        self,
        expr: dict[str, Any],
        expected_type: dict[str, Any],
        nid: str,
        env: dict[str, dict[str, Any]],
        caught_excs: set[str],
    ) -> dict[str, Any] | None:
        op = expr["op"]

        if op == "pure_op":
            name = expr["name"]
            arg_types = [self._resolve_atom(a, env, nid) for a in expr["args"]]
            if any(t is None for t in arg_types):
                return None
            if name == "const":
                return arg_types[0] if len(arg_types) == 1 else None
            if name in ("add", "sub", "mul", "div", "mod"):
                if len(arg_types) != 2 or not _types_equal(arg_types[0], arg_types[1]) or arg_types[0]["base"] not in ("Int64", "Float64"):
                    self._add_diag(
                        "type_check",
                        "E_OP_TYPE_MISMATCH",
                        f"'{name}' requires two identical Int64 or Float64 operands (zero implicit coercion)",
                        culprit_nodes=[nid],
                    )
                    return None
                return arg_types[0]
            if name == "neg":
                if len(arg_types) != 1 or arg_types[0]["base"] not in ("Int64", "Float64"):
                    self._add_diag("type_check", "E_OP_TYPE_MISMATCH", "'neg' requires one Int64 or Float64 operand", culprit_nodes=[nid])
                    return None
                return arg_types[0]
            if name in ("eq", "ne", "lt", "le", "gt", "ge"):
                if len(arg_types) != 2 or not _types_equal(arg_types[0], arg_types[1]):
                    self._add_diag("type_check", "E_OP_TYPE_MISMATCH", f"'{name}' requires two operands of identical type", culprit_nodes=[nid])
                    return None
                return {"base": "Bool"}
            if name in ("and", "or"):
                if len(arg_types) != 2 or arg_types[0]["base"] != "Bool" or arg_types[1]["base"] != "Bool":
                    self._add_diag("type_check", "E_OP_TYPE_MISMATCH", f"'{name}' requires two Bool operands", culprit_nodes=[nid])
                    return None
                return {"base": "Bool"}
            if name == "not":
                if len(arg_types) != 1 or arg_types[0]["base"] != "Bool":
                    self._add_diag("type_check", "E_OP_TYPE_MISMATCH", "'not' requires one Bool operand", culprit_nodes=[nid])
                    return None
                return {"base": "Bool"}
            if name == "len":
                if len(arg_types) != 1 or arg_types[0]["base"] not in ("Seq", "Text", "Bytes"):
                    self._add_diag("type_check", "E_OP_TYPE_MISMATCH", "'len' requires Seq, Text, or Bytes", culprit_nodes=[nid])
                    return None
                return {"base": "Int64"}
            if name == "concat":
                if len(arg_types) != 2 or arg_types[0]["base"] != "Text" or arg_types[1]["base"] != "Text":
                    self._add_diag("type_check", "E_OP_TYPE_MISMATCH", "'concat' requires two Text operands", culprit_nodes=[nid])
                    return None
                return {"base": "Text"}
            return None

        if op == "call":
            target = expr["target"]
            table = self.dep_units if expr["target_kind"] == "unit" else self.dep_pkgs
            if target not in table:
                self._add_diag("type_check", "E_UNDECLARED_DEP", f"Call target '{target}' not declared in deps", culprit_nodes=[nid])
                return None
            sig = table[target]
            self._require_domain(sig["domain"], nid, f"call '{target}'")
            arg_types = [self._resolve_atom(a, env, nid) for a in expr["args"]]
            if len(arg_types) != len(sig["params"]):
                self._add_diag(
                    "type_check",
                    "E_ARITY_MISMATCH",
                    f"Call '{target}' expects {len(sig['params'])} args, got {len(arg_types)}",
                    culprit_nodes=[nid],
                )
                return sig["returns"]
            for i, (at, pt) in enumerate(zip(arg_types, sig["params"])):
                if at is not None and not _types_equal(at, pt):
                    self._add_diag(
                        "type_check",
                        "E_ARG_TYPE_MISMATCH",
                        f"Call '{target}' arg {i} is {_fmt_type_short(at)}, expected {_fmt_type_short(pt)}",
                        culprit_nodes=[nid],
                    )
            return sig["returns"]

        if op == "record":
            rname = expr["type"]
            if rname not in self.records:
                self._add_diag("type_check", "E_UNKNOWN_TYPE", f"Unknown record type '{rname}'", culprit_nodes=[nid])
                return None
            schema = self.records[rname]
            provided: dict[str, dict[str, Any] | None] = {}
            for f in expr["fields"]:
                provided[f["name"]] = self._resolve_atom(f["value"], env, nid)
            missing = set(schema.keys()) - set(provided.keys())
            extra = set(provided.keys()) - set(schema.keys())
            if missing or extra:
                self._add_diag(
                    "type_check",
                    "E_RECORD_FIELDS_MISMATCH",
                    f"Record '{rname}' mismatch: missing={sorted(missing)}, extra={sorted(extra)}",
                    culprit_nodes=[nid],
                )
            for fname, ftype in schema.items():
                if fname in provided and provided[fname] is not None and not _types_equal(provided[fname], ftype):
                    self._add_diag(
                        "type_check",
                        "E_FIELD_TYPE_MISMATCH",
                        f"Field '{rname}.{fname}' expects {_fmt_type_short(ftype)}, got {_fmt_type_short(provided[fname])}",
                        culprit_nodes=[nid],
                    )
            return {"base": rname}

        if op == "sum":
            sname, tag = expr["type"], expr["tag"]
            if sname not in self.sums or tag not in self.sums[sname]:
                self._add_diag("type_check", "E_UNKNOWN_VARIANT", f"Unknown sum variant '{sname}.{tag}'", culprit_nodes=[nid])
                return None
            exp_payload = self.sums[sname][tag]
            if exp_payload is not None:
                if expr.get("payload") is None:
                    self._add_diag("type_check", "E_MISSING_PAYLOAD", f"Variant '{sname}.{tag}' requires payload", culprit_nodes=[nid])
                else:
                    pt = self._resolve_atom(expr["payload"], env, nid)
                    if pt is not None and not _types_equal(pt, exp_payload):
                        self._add_diag("type_check", "E_TYPE_MISMATCH", f"Payload mismatch for '{sname}.{tag}'", culprit_nodes=[nid])
            return {"base": sname}

        if op == "seq":
            if not expr["items"]:
                return expected_type if expected_type["base"] == "Seq" else {"base": "Seq", "args": [{"base": "Unit"}]}
            elem_types = [self._resolve_atom(a, env, nid) for a in expr["items"]]
            first = next((t for t in elem_types if t is not None), None)
            if first is None:
                return None
            for t in elem_types:
                if t is not None and not _types_equal(t, first):
                    self._add_diag("type_check", "E_SEQ_HETEROGENEOUS", "All items in seq must share identical type", culprit_nodes=[nid])
                    break
            return {"base": "Seq", "args": [first]}

        if op == "field":
            tt = self._resolve_atom(expr["target"], env, nid)
            if tt is None:
                return None
            rname = tt["base"]
            if rname not in self.records or expr["field"] not in self.records[rname]:
                self._add_diag(
                    "type_check",
                    "E_UNKNOWN_FIELD",
                    f"Type '{rname}' has no field '{expr['field']}'",
                    culprit_nodes=[nid],
                )
                return None
            return self.records[rname][expr["field"]]

        if op == "match":
            st = self._resolve_atom(expr["scrutinee"], env, nid)
            arm_types: list[dict[str, Any]] = []
            has_wildcard = False
            covered_bools: set[bool] = set()
            covered_tags: set[str] = set()
            for arm in expr["arms"]:
                pat = arm["pattern"]
                arm_env = dict(env)
                if pat["kind"] == "wildcard":
                    has_wildcard = True
                elif pat["kind"] == "lit" and pat["type"] == "Bool":
                    covered_bools.add(bool(pat["value"]))
                elif pat["kind"] == "enum":
                    covered_tags.add(pat["tag"])
                elif pat["kind"] == "variant_bind":
                    covered_tags.add(pat["tag"])
                    if st is not None and st["base"] in self.sums:
                        payload_t = self.sums[st["base"]].get(pat["tag"])
                        if payload_t is not None:
                            arm_env[pat["var"]] = payload_t
                body = arm["body"]
                if body["kind"] == "atom":
                    at = self._resolve_atom(body["atom"], arm_env, nid)
                else:
                    at = self._check_block(body["block"], arm_env, caught_excs)
                if at is not None:
                    arm_types.append(at)
            # Exhaustiveness check on Bool and Sum types
            if st is not None and not has_wildcard:
                if st["base"] == "Bool" and covered_bools != {True, False}:
                    self._add_diag("type_check", "E_NON_EXHAUSTIVE_MATCH", "Bool match is not exhaustive", culprit_nodes=[nid])
                elif st["base"] in self.sums:
                    missing_tags = set(self.sums[st["base"]].keys()) - covered_tags
                    if missing_tags:
                        self._add_diag(
                            "type_check",
                            "E_NON_EXHAUSTIVE_MATCH",
                            f"Match on '{st['base']}' missing variants: {sorted(missing_tags)}",
                            culprit_nodes=[nid],
                        )
            if arm_types:
                first = arm_types[0]
                for at in arm_types[1:]:
                    if not _types_equal(at, first):
                        self._add_diag("type_check", "E_MATCH_ARM_MISMATCH", "Match arms return incompatible types", culprit_nodes=[nid])
                        break
                return first
            return None

        if op == "loop":
            if expr["bound"]["kind"] == "unbounded":
                self.termination_verified = False
            init = expr["init"]
            self._check_type_valid(init["type"], f"loop init {nid}")
            iv = self._resolve_atom(init["value"], env, nid)
            if iv is not None and not _types_equal(iv, init["type"]):
                self._add_diag("type_check", "E_TYPE_MISMATCH", "Loop init value does not match declared accumulator type", culprit_nodes=[nid])
            loop_env = dict(env)
            loop_env[init["name"]] = init["type"]
            return self._check_block(expr["body"], loop_env, caught_excs)

        if op == "try":
            local_caught = set(caught_excs)
            for c in expr["catches"]:
                local_caught.update(c["exceptions"])
            body_t = self._check_block(expr["body"], env, local_caught)
            for c in expr["catches"]:
                c_env = dict(env)
                c_env[c["var"]] = {"base": "Text"}
                ct = self._check_block(c["body"], c_env, caught_excs)
                if body_t is not None and ct is not None and not _types_equal(body_t, ct):
                    self._add_diag("type_check", "E_TRY_CATCH_TYPE_MISMATCH", "try and catch blocks must return identical type", culprit_nodes=[nid])
            if expr.get("finally"):
                f_env = dict(env)
                for fst in expr["finally"]:
                    self._check_stmt(fst, f_env, caught_excs)
            return body_t

        if op == "atomic":
            self._require_domain("effect", nid, "atomic memory transaction")
            has_compensable = False
            for hname in expr["handles"]:
                if hname not in self.dep_memories:
                    self._add_diag(
                        "memory_check",
                        "E_UNDECLARED_MEMORY",
                        f"Memory handle '{hname}' in atomic(...) not declared in deps",
                        culprit_nodes=[nid],
                    )
                    continue
                trait_name = self.dep_memories[hname]["trait"]
                profile = self.memory_traits.get(trait_name)
                if profile and profile.atomicity == "Compensable":
                    has_compensable = True
            if has_compensable and expr.get("on_abort") is None:
                self._add_diag(
                    "memory_check",
                    "E_ATOMIC_MISSING_COMPENSATION",
                    "atomic(...) includes a Compensable memory container and statically requires an explicit 'on_abort (e) { ... }' block",
                    culprit_nodes=[nid],
                )
            bt = self._check_block(expr["body"], env, caught_excs)
            if expr.get("on_abort") is not None:
                ab_env = dict(env)
                ab_env[expr["on_abort"]["var"]] = {"base": "Text"}
                self._check_block(expr["on_abort"]["body"], ab_env, caught_excs)
            return bt

        if op == "par":
            par_env = dict(env)
            branch_names: list[str] = []
            for br in expr["branches"]:
                self._check_type_valid(br["type"], f"par branch {br['name']}")
                bt = self._check_expr(br["expr"], br["type"], nid, env, caught_excs)
                if bt is not None and not _types_equal(bt, br["type"]):
                    self._add_diag("type_check", "E_TYPE_MISMATCH", f"par branch '{br['name']}' type mismatch", culprit_nodes=[nid])
                par_env[br["name"]] = br["type"]
                branch_names.append(br["name"])
            if expr["join_vars"] != branch_names:
                self._add_diag(
                    "type_check",
                    "E_PAR_JOIN_ORDER_MISMATCH",
                    f"par join vars {expr['join_vars']} must match branch lexical declaration order {branch_names}",
                    culprit_nodes=[nid],
                )
            return self._check_expr(expr["join_expr"], expected_type, nid, par_env, caught_excs)

        if op == "infer":
            self._require_domain("stochastic", nid, f"infer.{expr['mode']}")
            arg_map = {a["name"]: a["value"] for a in expr["args"]}
            if "carrier" not in arg_map or arg_map["carrier"]["kind"] != "lit":
                self._add_diag("type_check", "E_INFER_ARGS", "infer requires literal string 'carrier' argument", culprit_nodes=[nid])
                return None
            cname = arg_map["carrier"]["value"]
            if cname not in self.dep_carriers:
                self._add_diag("type_check", "E_UNDECLARED_CARRIER", f"Carrier '{cname}' not declared in deps", culprit_nodes=[nid])
                return None
            ctype = self.dep_carriers[cname]
            in_t, out_t = ctype["args"][0], ctype["args"][1]
            if "input" not in arg_map:
                self._add_diag("type_check", "E_INFER_ARGS", "infer requires 'input' argument", culprit_nodes=[nid])
            else:
                it = self._resolve_atom(arg_map["input"], env, nid)
                if it is not None and not _types_equal(it, in_t):
                    self._add_diag(
                        "type_check",
                        "E_ARG_TYPE_MISMATCH",
                        f"Carrier '{cname}' expects input {_fmt_type_short(in_t)}, got {_fmt_type_short(it)}",
                        culprit_nodes=[nid],
                    )
            if expr["mode"] == "seeded":
                if "seed" not in arg_map:
                    self._add_diag("type_check", "E_INFER_ARGS", "infer.seeded requires 'seed: Int64'", culprit_nodes=[nid])
                else:
                    st = self._resolve_atom(arg_map["seed"], env, nid)
                    if st is not None and st["base"] != "Int64":
                        self._add_diag("type_check", "E_ARG_TYPE_MISMATCH", "infer.seeded 'seed' must be Int64", culprit_nodes=[nid])
            return {"base": "StateFrame", "args": [out_t]}

        if op == "seam":
            self._require_domain("stochastic", nid, "seam")
            ft = self._resolve_atom(expr["frame"], env, nid)
            if ft is not None and ft["base"] != "StateFrame":
                self._add_diag("type_check", "E_TYPE_MISMATCH", "seam requires a StateFrame<T> argument", culprit_nodes=[nid])
                return None
            return ft

        if op == "frame.value":
            self._require_domain("stochastic", nid, "frame.value")
            ft = self._resolve_atom(expr["frame"], env, nid)
            if ft is None:
                return None
            if ft["base"] != "StateFrame":
                self._add_diag("type_check", "E_TYPE_MISMATCH", "frame.value requires a StateFrame<T> argument", culprit_nodes=[nid])
                return None
            return ft["args"][0]

        if op == "tool.project":
            self._require_domain("effect", nid, "tool.project")
            self._resolve_atom(expr["frame"], env, nid)
            tname = expr["tool"]
            if tname not in self.dep_tools:
                self._add_diag("type_check", "E_UNDECLARED_TOOL", f"Projector tool '{tname}' not declared in deps", culprit_nodes=[nid])
                return None
            return self.dep_tools[tname]["args"][1]

        if op == "mem":
            self._require_domain("effect", nid, f"mem.{expr['verb']}")
            hname = expr["handle"]
            if hname not in self.dep_memories:
                self._add_diag("memory_check", "E_UNDECLARED_MEMORY", f"Memory handle '{hname}' not declared in deps", culprit_nodes=[nid])
                return None
            val_t = self.dep_memories[hname]["args"][0]
            for a in expr["args"]:
                self._resolve_atom(a, env, nid)
            if expr["verb"] in ("write", "append"):
                return {"base": "Unit"}
            if expr["verb"] == "read":
                return {"base": "Option", "args": [val_t]}
            if expr["verb"] == "query":
                return {"base": "Seq", "args": [val_t]}

        return None


def verify_unit(
    ir_unit: dict[str, Any],
    *,
    memory_traits: dict[str, MemoryTraitProfile] | None = None,
    smt_backend: SMTBackend | None = None,
) -> VerificationReport:
    """Run full RFC-0002 v1.2 + RFC-0004 static & contract verification on a Canonical IR unit."""
    return StaticChecker(ir_unit, memory_traits=memory_traits, smt_backend=smt_backend).check()
