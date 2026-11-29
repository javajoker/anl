"""
M1 Acceptance Test Suite for prototype/core (RFC-0001, RFC-0002 v1.2, RFC-0004, RFC-0006).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

CORE_DIR = Path(__file__).resolve().parents[1]
if str(CORE_DIR) not in sys.path:
    sys.path.insert(0, str(CORE_DIR))

from yaanl_core import (  # noqa: E402
    MemoryTraitProfile,
    YAANLParseError,
    canonical_json,
    compute_logical_hash,
    compute_spec_hash,
    parse_unit,
    print_unit,
    verify_unit,
)
from yaanl_core.cli import main as cli_main  # noqa: E402

EXAMPLES = CORE_DIR / "examples"


def test_golden_scenario1_parse_roundtrip_and_verify() -> None:
    src = (EXAMPLES / "scenario1_pricing.yaanl").read_text(encoding="utf-8")
    ir1 = parse_unit(src)
    report = verify_unit(ir1)
    assert report.passed, report.to_dict()
    assert report.termination_verified is True

    # Bijective round-trip: parse(print(ir)) == ir
    printed = print_unit(ir1)
    ir2 = parse_unit(printed)
    assert canonical_json(ir1) == canonical_json(ir2)


def test_golden_scenario2_parse_roundtrip_and_verify() -> None:
    src = (EXAMPLES / "scenario2_risk.yaanl").read_text(encoding="utf-8")
    ir1 = parse_unit(src)
    report = verify_unit(ir1)
    assert report.passed, report.to_dict()

    printed = print_unit(ir1)
    ir2 = parse_unit(printed)
    assert canonical_json(ir1) == canonical_json(ir2)


def test_dual_comments_excluded_from_logical_hash() -> None:
    src1 = (EXAMPLES / "scenario1_pricing.yaanl").read_text(encoding="utf-8")
    src2 = src1.replace(
        "pure arithmetic tier A; eligible for direct Rust/WASM native codegen",
        "completely different ai hint text",
    ).replace(
        "Computes final order price with a deterministic 10% VIP discount; provably positive and bounded by input amount.",
        "全新的中文人类说明注释，不应影响逻辑哈希",
    )
    ir1 = parse_unit(src1)
    ir2 = parse_unit(src2)
    assert compute_logical_hash(ir1) == compute_logical_hash(ir2)
    assert compute_spec_hash(ir1) == compute_spec_hash(ir2)
    assert ir1["metadata"] != ir2["metadata"]


def test_atomic_memory_compensation_and_open_custom_trait() -> None:
    base_template = """
    unit "mem.tx_demo@1.0.0"
    domain effect tier B

    deps {
      mem "acct" : MemHandle<ExactStore, Int64>;
      mem "vec"  : MemHandle<SemanticMemory, Text>;
    }

    spec {
      in  x : Int64;
      out r : Int64;
    }

    impl {
      n1: Int64 = atomic("acct", "vec") {
        n2: Unit = mem.write("acct", x);
        n3: Unit = mem.write("vec", "summary");
        return x;
      } __ON_ABORT__;
      return n1;
    }
    """

    # Missing on_abort for Compensable SemanticMemory MUST fail statically
    ir_bad = parse_unit(base_template.replace("__ON_ABORT__", ""))
    rep_bad = verify_unit(ir_bad)
    assert not rep_bad.passed
    assert any(d.error_code == "E_ATOMIC_MISSING_COMPENSATION" for d in rep_bad.diagnostics)

    # Providing on_abort MUST pass and round-trip cleanly
    on_abort = 'on_abort (e) { n4: Int64 = const(0); return n4; }'
    ir_ok = parse_unit(base_template.replace("__ON_ABORT__", on_abort))
    rep_ok = verify_unit(ir_ok)
    assert rep_ok.passed, rep_ok.to_dict()
    assert canonical_json(ir_ok) == canonical_json(parse_unit(print_unit(ir_ok)))

    # Open 4-Axis Custom Trait (e.g., future FastWeightMemory) requires zero grammar changes
    custom_src = """
    unit "mem.future_latent@1.0.0"
    domain effect tier B

    deps {
      mem "fw" : MemHandle<FastWeightMemory, Bytes>;
    }

    spec {
      in  b : Bytes;
      out u : Unit;
    }

    impl {
      n1: Unit = atomic("fw") {
        n2: Unit = mem.write("fw", b);
        return n2;
      };
      return n1;
    }
    """
    ir_custom = parse_unit(custom_src)
    # Unknown trait rejected when unregistered
    assert any(d.error_code == "E_UNKNOWN_MEM_TRAIT" for d in verify_unit(ir_custom).diagnostics)
    # Registered via open 4-axis profile -> passes cleanly
    custom_profile = {
        "FastWeightMemory": MemoryTraitProfile(
            "FastWeightMemory", "LatentOpaque", "TensorParametric", "VersionedMVCC", "AtomicRollback"
        )
    }
    assert verify_unit(ir_custom, memory_traits=custom_profile).passed


def test_par_join_lexical_order_and_loop_termination() -> None:
    par_src = """
    unit "conc.consensus@1.0.0"
    domain pure tier A

    types {
      record Pair { a: Int64, b: Int64 };
    }

    spec {
      in  x : Int64;
      out p : Pair;
    }

    impl {
      n1: Pair = par {
        b1: Int64 = add(x, 1);
        b2: Int64 = mul(x, 2);
      } join (b1, b2) => record.Pair { a: b1, b: b2 };
      return n1;
    }
    """
    ir = parse_unit(par_src)
    rep = verify_unit(ir)
    assert rep.passed, rep.to_dict()
    assert canonical_json(ir) == canonical_json(parse_unit(print_unit(ir)))

    # Swapped join order must fail lexical determinism rule
    ir_bad_par = parse_unit(par_src.replace("join (b1, b2)", "join (b2, b1)"))
    rep_bad_par = verify_unit(ir_bad_par)
    assert any(d.error_code == "E_PAR_JOIN_ORDER_MISMATCH" for d in rep_bad_par.diagnostics)

    # Unbounded loop permitted under C5 but sets termination_verified=False
    loop_src = """
    unit "loop.demo@1.0.0"
    domain pure tier A

    spec {
      in  x : Int64;
      out y : Int64;
    }

    impl {
      n1: Int64 = loop (unbounded) init (acc: Int64 = x) {
        n2: Int64 = add(acc, 1);
        return n2;
      };
      return n1;
    }
    """
    rep_loop = verify_unit(parse_unit(loop_src))
    assert rep_loop.passed
    assert rep_loop.termination_verified is False


def test_negative_diagnostics_ssa_types_domain_and_smt() -> None:
    # 1. SSA redefinition
    ssa_dup = """
    unit "neg.ssa@1.0.0"
    domain pure tier A
    spec { in x : Int64; out y : Int64; }
    impl {
      n1: Int64 = add(x, 1);
      n1: Int64 = add(x, 2);
      return n1;
    }
    """
    rep = verify_unit(parse_unit(ssa_dup))
    assert any(d.error_code == "E_SSA_REDEFINITION" and "n1" in d.culprit_nodes for d in rep.diagnostics)

    # 2. Implicit Int64/Float64 coercion forbidden
    coercion = """
    unit "neg.coerce@1.0.0"
    domain pure tier A
    spec { in x : Int64; out y : Float64; }
    impl {
      n1: Float64 = add(x, 1.0);
      return n1;
    }
    """
    rep = verify_unit(parse_unit(coercion))
    assert any(d.error_code == "E_OP_TYPE_MISMATCH" for d in rep.diagnostics)

    # 3. Tier A purity violation & pure calling effect pkg
    tier_bad = """
    unit "neg.tier@1.0.0"
    domain pure tier A
    deps { pkg "yaanl.std/jlog@1.2.0::emit" : effect (Text) -> Unit; }
    spec { in s : Text; out u : Unit; }
    impl {
      n1: Unit = call "yaanl.std/jlog@1.2.0::emit"(s);
      return n1;
    }
    """
    rep = verify_unit(parse_unit(tier_bad))
    assert any(d.error_code == "E_DOMAIN_VIOLATION" and "n1" in d.culprit_nodes for d in rep.diagnostics)

    # 4. Broken postcondition in Scenario 1 emits counterexample + culprit_nodes + minimal_dep_slice
    src = (EXAMPLES / "scenario1_pricing.yaanl").read_text(encoding="utf-8")
    broken_src = src.replace("mul(amount, 0.9)", "mul(amount, 0.95)")
    rep = verify_unit(parse_unit(broken_src))
    assert not rep.passed
    diag = rep.diagnostics[0].to_dict()
    assert diag["schema"] == "yaanl.diag/v1"
    assert diag["error_code"] == "E_POSTCONDITION_UNPROVEN"
    assert diag["contract_id"] == "c_post_vip"
    assert diag["culprit_nodes"] == ["n2"]
    assert diag["minimal_dep_slice"] == ["n1", "n2"]
    assert diag["counterexample"]["is_vip"] is True

    # 5. Unsatisfiable Spec -> E_SPEC_UNSAT
    unsat = """
    unit "neg.unsat@1.0.0"
    domain pure tier A
    spec {
      in  x : Int64 where (x > 10);
      out y : Int64;
      pre c_pre_bad : (x < 5);
    }
    impl {
      n1: Int64 = add(x, 1);
      return n1;
    }
    """
    rep = verify_unit(parse_unit(unsat))
    assert any(d.error_code == "E_SPEC_UNSAT" for d in rep.diagnostics)

    # 6. Parse error yields yaanl.diag/v1
    with pytest.raises(YAANLParseError) as exc_info:
        parse_unit('unit "bad" domain pure tier A')
    assert exc_info.value.diagnostic.to_dict()["schema"] == "yaanl.diag/v1"


def test_cli_commands(capsys: pytest.CaptureFixture[str]) -> None:
    f = str(EXAMPLES / "scenario1_pricing.yaanl")
    assert cli_main(["verify", f]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["status"] == "PASSED"

    assert cli_main(["hash", f]) == 0
    h = json.loads(capsys.readouterr().out)
    assert h["logical_hash"].startswith("sha256:")
    assert h["spec_hash"].startswith("sha256:")
