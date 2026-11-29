"""
Closed-Loop Multi-Agent AI-Native Engineering Team Test Suite.
Spawns the REAL YAANL Stdio MCP Server (`mcp/run_mcp_server.sh`) over pipes and exercises
the full 5-phase engineering lifecycle (Align -> Verify/Patch -> Native Rust Build/Run ->
Human Debug Path A & Path B -> Unsat Escalation) as a team of AI-Native Engineers.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from harness import (  # noqa: E402
    EngineeringTeamOrchestrator,
    StdioMCPClient,
    load_role_prompt,
)


class SimulatedAINativeTeamBackend:
    """
    Deterministic multi-agent backend exercising every real feedback signal from the
    live YAANL MCP Server (Typed Holes, yaanl.diag/v1 counterexamples, surgical patching,
    Path B human debug evolution, and E_SPEC_UNSAT escalation).
    """

    model_name = "simulated-ai-native-team-v1"

    def align_requirement(
        self,
        requirement_nl: str,
        *,
        clarification: str | None = None,
        ebnf_cheatsheet: str = "",
    ) -> tuple[str, list[str]]:
        assert "unit" in ebnf_cheatsheet and "spec" in ebnf_cheatsheet

        if "contradictory" in requirement_nl.lower():
            return (
                """
unit "policy.contradict@1.0.0"
domain pure tier A

spec {
  in  x : Int64 where (x > 100);
  out y : Int64;
  pre c_pre_conflict : (x < 50);
}

impl {
  n1: Int64 = add(x, 1);
  return n1;
}
""",
                [],
            )

        # Phase A: If VIP shipping fee is not yet clarified, explicitly report Typed Hole!
        if clarification is None:
            return ("", ["vip_shipping_fee_under_200"])

        # Phase B initial draft: Aligner + Programmer write a buggy Impl (8.0 instead of 5.0 for VIP)
        # so the live MCP verifier catches E_POSTCONDITION_UNPROVEN with a real counterexample!
        return (
            """
unit "shipping.calc_fee@1.0.0"
domain pure tier A

spec {
  in  amount : Float64 where (amount > 0.0);
  in  is_vip : Bool;
  out fee    : Float64 where (fee >= 0.0 && fee <= 15.0);
  post c_post_free : (amount >= 200.0 => fee == 0.0);
  post c_post_vip  : (is_vip == true => fee <= 5.0);
}

@ai-hint {
  lowering_note: "Tier A pure shipping rules; compile directly to standalone native binary";
}

impl {
  n1: Bool    = ge(amount, 200.0);
  n2: Float64 = match (is_vip) {
    true  => 8.0;
    false => 15.0;
  };
  n3: Float64 = match (n1) {
    true  => 0.0;
    false => n2;
  };
  return n3;
}

@doc "Shipping fee calculator: free for orders >= 200.0, discounted for VIP, 15.0 standard."
""",
            [],
        )

    def implement_or_patch(self, source: str, diagnostics: list[dict[str, Any]], round_idx: int) -> str:
        # AI-Native Programmer inspects yaanl.diag/v1 counterexample and surgically patches ONLY n2
        assert diagnostics[0]["schema"] == "yaanl.diag/v1"
        assert diagnostics[0]["error_code"] == "E_POSTCONDITION_UNPROVEN"
        assert diagnostics[0]["contract_id"] == "c_post_vip"
        assert "n2" in diagnostics[0]["minimal_dep_slice"]
        assert diagnostics[0]["counterexample"]["is_vip"] is True
        return source.replace("true  => 8.0;", "true  => 5.0;")

    def evolve_from_debug_feedback(self, current_source: str, human_feedback: str) -> str:
        assert "3.0" in human_feedback
        return (
            current_source.replace("shipping.calc_fee@1.0.0", "shipping.calc_fee@1.1.0")
            .replace("fee <= 5.0", "fee <= 3.0")
            .replace("true => 5.0;", "true => 3.0;")
            .replace("true  => 5.0;", "true  => 3.0;")
        )


def test_live_stdio_mcp_handshake_tools_and_resources() -> None:
    with StdioMCPClient() as mcp:
        assert mcp.server_info["name"] == "yaanl-toolchain-mcp"

        tools = mcp.list_tools()
        tool_names = {t["name"] for t in tools}
        assert {
            "yaanl_parse",
            "yaanl_format",
            "yaanl_verify",
            "yaanl_handoff_validate",
            "yaanl_build",
            "yaanl_run_native",
            "yaanl_self_drive_step",
            "yaanl_intervene_trace",
        }.issubset(tool_names)

        resources = mcp.list_resources()
        uris = {r["uri"] for r in resources}
        assert "yaanl://docs/ebnf-cheatsheet" in uris
        assert "yaanl://examples/scenario1" in uris
        assert "yaanl://examples/scenario2" in uris

        s1 = mcp.read_resource("yaanl://examples/scenario1")
        v_res, is_err = mcp.call_tool("yaanl_verify", {"source": s1})
        assert not is_err
        assert v_res["status"] == "PASSED"


def test_portable_role_and_skill_prompts_loadable() -> None:
    for role in ("aligner-agent.md", "yaanl-programmer-agent.md", "verifier-release-agent.md"):
        prompt = load_role_prompt(role)
        assert "yaanl_verify" in prompt
        assert "RFC-0002" in prompt


def test_full_5phase_ai_native_engineering_team_closed_loop(tmp_path: Path) -> None:
    backend = SimulatedAINativeTeamBackend()

    with StdioMCPClient() as mcp:
        team = EngineeringTeamOrchestrator(mcp, backend)

        # ---- Phase A: Ambiguous requirement -> Aligner flags Typed Hole -> NEEDS_ALIGNMENT ----
        r_ambig = team.deliver_requirement(
            "Build a shipping fee calculator: orders >= 200.0 free, standard 15.0, VIP gets a discount.",
            clarification=None,
        )
        assert r_ambig.status == "NEEDS_ALIGNMENT"
        assert r_ambig.unresolved_holes == ["vip_shipping_fee_under_200"]

        # ---- Phase B & C: Clarified -> Programmer catches bug via yaanl.diag/v1 -> surgical patch ->
        #                   Verifier builds REAL native rustc binary & executes 4 test vectors ----
        r_rel = team.deliver_requirement(
            "Build a shipping fee calculator: orders >= 200.0 free, standard 15.0, VIP gets a discount.",
            clarification="VIP shipping fee under 200.0 is 5.0.",
            session_id="sess_shipping_v1",
            out_dir=tmp_path / "shipping_v1",
            test_vectors=[
                (["250.0", "false"], "0", 0),
                (["100.0", "true"], "5", 0),
                (["100.0", "false"], "15", 0),
                (["-10.0", "false"], "ContractViolation:in_amount", 1),
            ],
        )
        assert r_rel.status == "RELEASED", r_rel
        assert r_rel.unit_id == "shipping.calc_fee@1.0.0"
        assert r_rel.programmer_rounds == 2  # Round 1 failed c_post_vip, Round 2 surgically patched & converged!
        assert r_rel.bundle_manifest is not None
        assert r_rel.bundle_manifest["verification_certificate"]["external_ai_runtime_dependencies"] == 0
        assert all(t["passed"] for t in r_rel.test_results)

        # ---- Phase D1 (Path A): Live MCP trace intervention forks immutable branch & invalidates KV-Cache ----
        sample_trace = {
            "trace_id": "tr_shipping_prod_01",
            "bundle_fingerprint": r_rel.bundle_manifest["target_axis"]["target_fingerprint"],
            "determinism_grade": "D0",
            "events": [
                {
                    "logical_seq": 1,
                    "unit_id": "shipping.calc_fee@1.0.0",
                    "node_id": "n2",
                    "kind": "SEAM",
                    "seam_id": "s_fee_review",
                    "input_hash": "sha256:in1",
                    "output_hash": "sha256:out1",
                    "tensor_path_ref": "cas://tensors/t1",
                    "kv_cache_ref": "cas://kv/k1",
                },
                {
                    "logical_seq": 2,
                    "unit_id": "shipping.calc_fee@1.0.0",
                    "node_id": "n3",
                    "kind": "INFER",
                    "input_hash": "sha256:out1",
                    "output_hash": "sha256:out2",
                    "tensor_path_ref": "cas://tensors/t2",
                    "kv_cache_ref": "cas://kv/k2_stale",
                },
            ],
        }
        int_res, int_err = mcp.call_tool(
            "yaanl_intervene_trace",
            {"trace": sample_trace, "seam_id": "s_fee_review", "patched_value": {"fee": 3.0}},
        )
        assert not int_err
        assert int_res["cache_reused"] is False
        assert int_res["invalidated_kv_refs"] == ["cas://kv/k2_stale"]
        assert int_res["trace"]["parent_branch"] == "tr_shipping_prod_01"

        # ---- Phase D2 (Path B): Human debug feedback -> evolve to @1.1.0 -> real rustc native rebuild ----
        assert r_rel.formatted_source is not None
        r_v2 = team.evolve_from_debug_feedback(
            r_rel.formatted_source,
            "Change VIP shipping fee under 200.0 from 5.0 to 3.0 and release @1.1.0.",
            origin_trace_ref="tr_shipping_prod_01",
            out_dir=tmp_path / "shipping_v2",
            test_vectors=[
                (["100.0", "true"], "3", 0),
                (["100.0", "false"], "15", 0),
                (["250.0", "true"], "0", 0),
            ],
        )
        assert r_v2.status == "RELEASED", r_v2
        assert r_v2.unit_id == "shipping.calc_fee@1.1.0"
        assert r_v2.provenance is not None
        assert r_v2.provenance["anchor"]["origin_trace_ref"] == "tr_shipping_prod_01"
        assert all(t["passed"] for t in r_v2.test_results)

        # ---- Phase E: Contradictory spec -> live MCP immediately triggers ESCALATE_TO_ALIGNMENT ----
        r_unsat = team.deliver_requirement(
            "Build a contradictory rule where x > 100 and x < 50.",
            clarification="confirmed",
            session_id="sess_unsat",
        )
        assert r_unsat.status == "ESCALATE_TO_ALIGNMENT"
        assert r_unsat.programmer_rounds == 1
        assert r_unsat.escalation_reason == "E_SPEC_UNSAT"

        # Confirm real MCP tool calls actually drove every phase
        called_tools = {entry["tool"] for entry in mcp.tool_call_log}
        assert {
            "yaanl_handoff_validate",
            "yaanl_self_drive_step",
            "yaanl_format",
            "yaanl_build",
            "yaanl_run_native",
            "yaanl_intervene_trace",
        }.issubset(called_tools)
