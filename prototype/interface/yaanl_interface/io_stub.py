"""
Mandatory Outbound Record-and-Replay I/O Stub for ToolRef Adapters (RFC-0005 Section 3.2).
Protects T2/A9 replay determinism and prevents repeated external side effects during `yaanl replay`.
Status: PROTOTYPE (subject to rewrite).
"""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass
from typing import Any, Callable, Generic, Literal, TypeVar

InT = TypeVar("InT")
OutT = TypeVar("OutT")

StubMode = Literal["record", "replay", "live_io"]


def _req_hash(req: Any) -> str:
    raw = json.dumps(req, sort_keys=True, separators=(",", ":"), default=str, ensure_ascii=False)
    return "sha256:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class RecordedIOCall:
    logical_seq: int
    tool_ref: str
    request_hash: str
    response: Any
    status: Literal["OK", "ERROR"]


class ReplayMissingRecordError(Exception):
    """Raised during replay mode when no recorded outbound response matches (tool_ref, request_hash)."""


class IORecordingLog:
    """Immutable-append log of outbound ToolRef calls anchored to execution traces."""

    def __init__(self) -> None:
        self._records: list[RecordedIOCall] = []
        self._seq: int = 0

    def append(self, tool_ref: str, request_hash: str, response: Any, status: Literal["OK", "ERROR"]) -> RecordedIOCall:
        self._seq += 1
        rec = RecordedIOCall(
            logical_seq=self._seq,
            tool_ref=tool_ref,
            request_hash=request_hash,
            response=copy.deepcopy(response),
            status=status,
        )
        self._records.append(rec)
        return rec

    def lookup(self, tool_ref: str, request_hash: str, occurrence: int = 0) -> RecordedIOCall:
        matches = [r for r in self._records if r.tool_ref == tool_ref and r.request_hash == request_hash]
        if occurrence >= len(matches):
            raise ReplayMissingRecordError(
                f"No recorded response #{occurrence} for tool='{tool_ref}' request_hash='{request_hash}'"
            )
        return matches[occurrence]

    @property
    def records(self) -> tuple[RecordedIOCall, ...]:
        return tuple(self._records)


class RecordReplayToolStub(Generic[InT, OutT]):
    """
    Wraps any external MCP tool / REST API / legacy binary callable:
    - mode="record": invokes live tool and records exact response snapshot into IORecordingLog.
    - mode="replay": serves recorded snapshot with ZERO live calls (zero repeated side effects).
    - mode="live_io": explicit `--live-io` opt-in regression calling live tool directly.
    """

    def __init__(
        self,
        tool_ref: str,
        live_fn: Callable[[InT], OutT],
        recording_log: IORecordingLog,
        *,
        mode: StubMode = "record",
    ) -> None:
        self.tool_ref = tool_ref
        self._live_fn = live_fn
        self.recording_log = recording_log
        self.mode: StubMode = mode
        self._replay_cursors: dict[tuple[str, str], int] = {}

    def invoke(self, request: InT) -> OutT:
        rhash = _req_hash(request)

        if self.mode == "replay":
            key = (self.tool_ref, rhash)
            idx = self._replay_cursors.get(key, 0)
            rec = self.recording_log.lookup(self.tool_ref, rhash, occurrence=idx)
            self._replay_cursors[key] = idx + 1
            if rec.status == "ERROR":
                raise RuntimeError(f"Replayed tool error from '{self.tool_ref}': {rec.response}")
            return copy.deepcopy(rec.response)

        if self.mode == "live_io":
            return self._live_fn(request)

        # mode == "record"
        try:
            resp = self._live_fn(request)
        except Exception as exc:
            self.recording_log.append(self.tool_ref, rhash, str(exc), "ERROR")
            raise
        self.recording_log.append(self.tool_ref, rhash, resp, "OK")
        return resp
