"""
YAANL External Interface Toolchain Prototype (Layer 4: RFC-0005).
Status: PROTOTYPE (explicitly experimental; subject to rewrite).
"""

from .debug_loop import (
    DEBUG_FEEDBACK_VERSION,
    DebugFeedbackEnvelope,
    HumanDebugWorkflow,
    SelfDrivingController,
    SelfDrivingOutcome,
)
from .handoff_gate import HANDOFF_VERSION, EngineeringHandoffGate, HandoffEnvelope, HandoffResult
from .io_stub import IORecordingLog, RecordedIOCall, RecordReplayToolStub, ReplayMissingRecordError

__all__ = [
    "DEBUG_FEEDBACK_VERSION",
    "DebugFeedbackEnvelope",
    "EngineeringHandoffGate",
    "HANDOFF_VERSION",
    "HandoffEnvelope",
    "HandoffResult",
    "HumanDebugWorkflow",
    "IORecordingLog",
    "RecordReplayToolStub",
    "RecordedIOCall",
    "ReplayMissingRecordError",
    "SelfDrivingController",
    "SelfDrivingOutcome",
]
