"""
Universal Multi-Agent Harness for YAANL AI-Native Engineering Teams.
Supports any LLM via pluggable AgentBackend (including OpenAICompatibleBackend using stdlib urllib
for OpenAI / Gemini / Anthropic-proxy / vLLM / Ollama / llama.cpp, plus deterministic CI backends).
Drives the real YAANL Toolchain Control Plane exclusively through live StdioMCPClient.
Status: PROTOTYPE (subject to rewrite).
"""

from __future__ import annotations

import json
import os
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from .mcp_client import StdioMCPClient

REPO_ROOT = Path(__file__).resolve().parent.parent
AGENTS_DIR = REPO_ROOT / "agents"
SKILL_FILE = REPO_ROOT / "skills" / "yaanl-engineer" / "SKILL.md"


def load_role_prompt(role_filename: str) -> str:
    """Load portable agent role specification + YAANL engineer skill."""
    role_text = (AGENTS_DIR / role_filename).read_text(encoding="utf-8")
    skill_text = SKILL_FILE.read_text(encoding="utf-8")
    return f"{role_text}\n\n---\n\n{skill_text}"


class AgentBackend(Protocol):
    """Model-agnostic backend protocol usable by any LLM or deterministic test agent."""

    model_name: str

    def align_requirement(
        self,
        requirement_nl: str,
        *,
        clarification: str | None = None,
        ebnf_cheatsheet: str = "",
    ) -> tuple[str, list[str]]:
        """Return (candidate_yaanl_source, unresolved_holes)."""
        ...

    def implement_or_patch(
        self,
        source: str,
        diagnostics: list[dict[str, Any]],
        round_idx: int,
    ) -> str:
        """Produce initial Impl or surgical SSA patch guided by yaanl.diag/v1."""
        ...

    def evolve_from_debug_feedback(
        self,
        current_source: str,
        human_feedback: str,
    ) -> str:
        """Produce updated .yaanl unit for Path B permanent evolution."""
        ...


class OpenAICompatibleBackend:
    """
    Zero-dependency adapter connecting ANY OpenAI-compatible LLM endpoint
    (OpenAI, Gemini OpenAI-compat, vLLM, Ollama, llama.cpp server) to the YAANL Agent Harness.
    Configure via YAANL_LLM_BASE_URL, YAANL_LLM_API_KEY, YAANL_LLM_MODEL.
    """

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        model_name: str | None = None,
    ) -> None:
        self.base_url = (base_url or os.environ.get("YAANL_LLM_BASE_URL", "http://localhost:11434/v1")).rstrip("/")
        self.api_key = api_key or os.environ.get("YAANL_LLM_API_KEY", "")
        self.model_name = model_name or os.environ.get("YAANL_LLM_MODEL", "qwen2.5-coder:7b")

    def _chat(self, system_prompt: str, user_prompt: str) -> str:
        req_body = json.dumps(
            {
                "model": self.model_name,
                "temperature": 0.0,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
        ).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        req = urllib.request.Request(f"{self.base_url}/chat/completions", data=req_body, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"]

    def align_requirement(
        self,
        requirement_nl: str,
        *,
        clarification: str | None = None,
        ebnf_cheatsheet: str = "",
    ) -> tuple[str, list[str]]:
        sys_p = load_role_prompt("aligner-agent.md")
        usr_p = f"EBNF Cheatsheet:\n{ebnf_cheatsheet}\n\nRequirement:\n{requirement_nl}\nClarification: {clarification or 'None'}\nReturn ONLY valid .yaanl source."
        return self._chat(sys_p, usr_p), []

    def implement_or_patch(self, source: str, diagnostics: list[dict[str, Any]], round_idx: int) -> str:
        sys_p = load_role_prompt("yaanl-programmer-agent.md")
        usr_p = f"Current .yaanl:\n{source}\n\nDiagnostics (yaanl.diag/v1):\n{json.dumps(diagnostics, indent=2)}\nReturn ONLY patched .yaanl source."
        return self._chat(sys_p, usr_p)

    def evolve_from_debug_feedback(self, current_source: str, human_feedback: str) -> str:
        sys_p = load_role_prompt("aligner-agent.md")
        usr_p = f"Current .yaanl:\n{current_source}\n\nHuman Debug Feedback:\n{human_feedback}\nReturn ONLY updated .yaanl source."
        return self._chat(sys_p, usr_p)


@dataclass
class TeamDeliveryReport:
    status: str  # "RELEASED" | "NEEDS_ALIGNMENT" | "ESCALATE_TO_ALIGNMENT" | "BUILD_FAILED"
    unit_id: str | None = None
    unresolved_holes: list[str] = field(default_factory=list)
    programmer_rounds: int = 0
    formatted_source: str | None = None
    logical_hash: str | None = None
    spec_hash: str | None = None
    binary_path: str | None = None
    bundle_manifest: dict[str, Any] | None = None
    test_results: list[dict[str, Any]] = field(default_factory=list)
    provenance: dict[str, Any] | None = None
    escalation_reason: str | None = None
    diagnostics: list[dict[str, Any]] = field(default_factory=list)


class EngineeringTeamOrchestrator:
    """
    Coordinates the 3-role AI-Native Engineering Team (Aligner -> Programmer -> Verifier/Release)
    exclusively through a live StdioMCPClient connected to YAANL's MCP Server.
    """

    def __init__(self, mcp: StdioMCPClient, backend: AgentBackend) -> None:
        self.mcp = mcp
        self.backend = backend

    def deliver_requirement(
        self,
        requirement_nl: str,
        *,
        clarification: str | None = None,
        session_id: str = "sess_1",
        out_dir: Path | None = None,
        test_vectors: list[tuple[list[str], str | None, int]] | None = None,
        max_rounds: int = 4,
    ) -> TeamDeliveryReport:
        # 1. Aligner reads live EBNF cheatsheet from MCP resources
        cheatsheet = self.mcp.read_resource("yaanl://docs/ebnf-cheatsheet")
        candidate_src, holes = self.backend.align_requirement(
            requirement_nl,
            clarification=clarification,
            ebnf_cheatsheet=cheatsheet,
        )

        # 2. Aligner checks holes via Engineering Handoff Gate
        if holes:
            handoff_res, _ = self.mcp.call_tool(
                "yaanl_handoff_validate",
                {
                    "source": candidate_src,
                    "handoff_kind": "SPEC_UPDATE",
                    "source_modality": "natural_language",
                    "alignment_model": self.backend.model_name,
                    "raw_source_snapshot": requirement_nl,
                    "unresolved_holes": holes,
                },
            )
            return TeamDeliveryReport(
                status=handoff_res["status"],
                unresolved_holes=handoff_res.get("unresolved_holes", []),
            )

        # 3. AI-Native Programmer runs self-driving verify -> surgical patch loop via MCP
        current_src = candidate_src
        rounds = 0
        last_step: dict[str, Any] = {}
        for r in range(1, max_rounds + 1):
            rounds = r
            step_res, _ = self.mcp.call_tool(
                "yaanl_self_drive_step",
                {"session_id": session_id, "source": current_src, "max_rounds": max_rounds},
            )
            last_step = step_res
            if step_res["status"] == "CONVERGED":
                break
            if step_res["status"] == "ESCALATE_TO_ALIGNMENT":
                return TeamDeliveryReport(
                    status="ESCALATE_TO_ALIGNMENT",
                    programmer_rounds=rounds,
                    escalation_reason=step_res.get("reason", "Escalated to Layer 4A"),
                    diagnostics=step_res.get("diagnostics", []),
                )
            # CONTINUE -> Programmer surgically patches based on yaanl.diag/v1
            current_src = self.backend.implement_or_patch(current_src, step_res.get("diagnostics", []), r)

        if last_step.get("status") != "CONVERGED":
            return TeamDeliveryReport(
                status="ESCALATE_TO_ALIGNMENT",
                programmer_rounds=rounds,
                escalation_reason="Did not converge within max_rounds",
                diagnostics=last_step.get("diagnostics", []),
            )

        # 4. Handoff Gate final sign-off with INTERFACE_ALIGNMENT provenance
        handoff_ok, is_err = self.mcp.call_tool(
            "yaanl_handoff_validate",
            {
                "source": current_src,
                "handoff_kind": "FULL_UNIT",
                "source_modality": "natural_language",
                "alignment_model": self.backend.model_name,
                "raw_source_snapshot": f"{requirement_nl} | clarification={clarification}",
            },
        )
        if is_err:
            return TeamDeliveryReport(status="BUILD_FAILED", diagnostics=handoff_ok.get("diagnostics", []))

        # 5. Canonical bijective formatting via MCP
        fmt_res, _ = self.mcp.call_tool("yaanl_format", {"source": current_src})

        # 6. Verifier & Release Agent builds real native binary via rustc & runs regression vectors
        build_args: dict[str, Any] = {"source": fmt_res["formatted"], "build_mode": "release"}
        if out_dir is not None:
            build_args["out_dir"] = str(out_dir)
        build_res, build_err = self.mcp.call_tool("yaanl_build", build_args)
        if build_err:
            return TeamDeliveryReport(status="BUILD_FAILED", diagnostics=[build_res])

        vec_results: list[dict[str, Any]] = []
        for cli_args, expected_out, expected_rc in test_vectors or []:
            run_res, _ = self.mcp.call_tool(
                "yaanl_run_native",
                {"binary_path": build_res["binary_path"], "args": cli_args},
            )
            passed = run_res["returncode"] == expected_rc and (
                expected_out is None or run_res["stdout"] == expected_out or expected_out in run_res["stderr"]
            )
            vec_results.append({"args": cli_args, "passed": passed, **run_res})
            if not passed:
                return TeamDeliveryReport(
                    status="BUILD_FAILED",
                    unit_id=handoff_ok.get("unit_id"),
                    binary_path=build_res["binary_path"],
                    bundle_manifest=build_res["manifest"],
                    test_results=vec_results,
                )

        return TeamDeliveryReport(
            status="RELEASED",
            unit_id=handoff_ok.get("unit_id"),
            programmer_rounds=rounds,
            formatted_source=fmt_res["formatted"],
            logical_hash=fmt_res["logical_hash"],
            spec_hash=fmt_res["spec_hash"],
            binary_path=build_res["binary_path"],
            bundle_manifest=build_res["manifest"],
            test_results=vec_results,
            provenance=handoff_ok.get("provenance"),
        )

    def evolve_from_debug_feedback(
        self,
        current_source: str,
        human_feedback: str,
        *,
        origin_trace_ref: str,
        out_dir: Path | None = None,
        test_vectors: list[tuple[list[str], str | None, int]] | None = None,
    ) -> TeamDeliveryReport:
        """Path B permanent evolution driven by human multi-modal debug feedback."""
        updated_src = self.backend.evolve_from_debug_feedback(current_source, human_feedback)
        handoff, is_err = self.mcp.call_tool(
            "yaanl_handoff_validate",
            {
                "source": updated_src,
                "handoff_kind": "FULL_UNIT",
                "source_modality": "human_debug_feedback",
                "alignment_model": self.backend.model_name,
                "raw_source_snapshot": human_feedback,
                "origin_trace_ref": origin_trace_ref,
            },
        )
        if is_err:
            return TeamDeliveryReport(status="BUILD_FAILED", diagnostics=handoff.get("diagnostics", []))

        build_args: dict[str, Any] = {"source": updated_src, "build_mode": "release"}
        if out_dir is not None:
            build_args["out_dir"] = str(out_dir)
        build_res, build_err = self.mcp.call_tool("yaanl_build", build_args)
        if build_err:
            return TeamDeliveryReport(status="BUILD_FAILED", diagnostics=[build_res])

        vec_results: list[dict[str, Any]] = []
        for cli_args, expected_out, expected_rc in test_vectors or []:
            run_res, _ = self.mcp.call_tool(
                "yaanl_run_native",
                {"binary_path": build_res["binary_path"], "args": cli_args},
            )
            passed = run_res["returncode"] == expected_rc and (
                expected_out is None or run_res["stdout"] == expected_out or expected_out in run_res["stderr"]
            )
            vec_results.append({"args": cli_args, "passed": passed, **run_res})
            if not passed:
                return TeamDeliveryReport(status="BUILD_FAILED", test_results=vec_results)

        return TeamDeliveryReport(
            status="RELEASED",
            unit_id=handoff.get("unit_id"),
            formatted_source=updated_src,
            logical_hash=handoff.get("logical_hash"),
            binary_path=build_res["binary_path"],
            bundle_manifest=build_res["manifest"],
            test_results=vec_results,
            provenance=handoff.get("provenance"),
        )
