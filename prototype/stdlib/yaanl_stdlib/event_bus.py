"""
Layer 2 Primitive Event Bus & Pluggable Business Observability Package Demo (jlog-yaanl)
(RFC-0003 Section 5.2, RFC-0004 Section 6, RFC-0006).
Status: PROTOTYPE (subject to rewrite).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Literal

EventKind = Literal[
    "unit_enter",
    "unit_exit",
    "seam_hit",
    "infer_done",
    "atomic_commit",
    "atomic_abort",
    "exception_raised",
    "mem_op",
    "intervention",
]


class LogicalClock:
    """Monotonic logical sequence clock serializing runtime events & concurrent memory ops."""

    def __init__(self, start: int = 0) -> None:
        self._seq = start

    def next_seq(self) -> int:
        self._seq += 1
        return self._seq

    @property
    def current(self) -> int:
        return self._seq


@dataclass(frozen=True)
class PrimitiveEvent:
    logical_seq: int
    kind: EventKind
    unit_id: str
    node_id: str
    data: dict[str, Any] = field(default_factory=dict)


EventSubscriber = Callable[[PrimitiveEvent], None]


class RuntimeEventBus:
    """Zero-business-logic Layer 2 primitive event bus."""

    def __init__(self, clock: LogicalClock | None = None) -> None:
        self.clock = clock or LogicalClock()
        self._subscribers: list[EventSubscriber] = []
        self._history: list[PrimitiveEvent] = []

    def subscribe(self, subscriber: EventSubscriber) -> None:
        self._subscribers.append(subscriber)

    def emit(self, kind: EventKind, unit_id: str, node_id: str, data: dict[str, Any] | None = None) -> PrimitiveEvent:
        ev = PrimitiveEvent(
            logical_seq=self.clock.next_seq(),
            kind=kind,
            unit_id=unit_id,
            node_id=node_id,
            data=dict(data or {}),
        )
        self._history.append(ev)
        for sub in list(self._subscribers):
            sub(ev)
        return ev

    @property
    def history(self) -> tuple[PrimitiveEvent, ...]:
        return tuple(self._history)


# ---- Pluggable Business Observability Suite Demo (analogous to jlog / slf4j) ----

LOG_LEVEL_RANK = {"DEBUG": 10, "INFO": 20, "WARN": 30, "ERROR": 40, "OFF": 100}

_EVENT_DEFAULT_SEVERITY: dict[EventKind, str] = {
    "unit_enter": "DEBUG",
    "unit_exit": "DEBUG",
    "mem_op": "DEBUG",
    "infer_done": "INFO",
    "seam_hit": "INFO",
    "atomic_commit": "INFO",
    "intervention": "WARN",
    "atomic_abort": "WARN",
    "exception_raised": "ERROR",
}


class JLogYaanl:
    """
    Sample pluggable Layer 3 business logging package (`jlog-yaanl`).
    Subscribes cleanly to Layer 2's RuntimeEventBus and lets AI programmers adjust
    business log verbosity dynamically with ZERO modifications to core units.
    """

    def __init__(self, level: str = "INFO") -> None:
        self.set_level(level)
        self.records: list[dict[str, Any]] = []

    def set_level(self, level: str) -> None:
        if level not in LOG_LEVEL_RANK:
            raise ValueError(f"Unknown log level: {level}")
        self.level = level

    def attach(self, bus: RuntimeEventBus) -> None:
        bus.subscribe(self.handle)

    def handle(self, event: PrimitiveEvent) -> None:
        severity = _EVENT_DEFAULT_SEVERITY[event.kind]
        if LOG_LEVEL_RANK[severity] >= LOG_LEVEL_RANK[self.level]:
            self.records.append(
                {
                    "seq": event.logical_seq,
                    "level": severity,
                    "kind": event.kind,
                    "unit_id": event.unit_id,
                    "node_id": event.node_id,
                    "data": event.data,
                }
            )
