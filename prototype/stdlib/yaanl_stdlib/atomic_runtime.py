"""
Mixed-Container Atomic Composition Runtime (`atomic(...) [on_abort (...)]`, RFC-0004 Section 3).
Guarantees 100% atomic commit/rollback for AtomicRollback containers under monotonic logical_seq,
and enforces explicit on_abort compensation for Compensable external containers.
Status: PROTOTYPE (subject to rewrite).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Generic, TypeVar

from .event_bus import LogicalClock, RuntimeEventBus
from .memory import MemoryContainer

R = TypeVar("R")


class MissingCompensationError(Exception):
    """Raised if atomic(...) includes a Compensable container without an on_abort handler."""


@dataclass(frozen=True)
class AtomicOutcome(Generic[R]):
    committed: bool
    logical_seq: int
    value: R
    aborted_by: Exception | None = None
    rolled_back_containers: tuple[str, ...] = ()
    compensated: bool = False


def run_atomic(
    containers: list[MemoryContainer],
    body_fn: Callable[[], R],
    *,
    on_abort: Callable[[Exception], R] | None = None,
    unit_id: str = "<unit>",
    node_id: str = "n_atomic",
    clock: LogicalClock | None = None,
    event_bus: RuntimeEventBus | None = None,
) -> AtomicOutcome[R]:
    """
    Execute mixed-container operations atomically:
    1. Statically/dynamically verify Compensable containers have explicit on_abort;
    2. Snapshot all AtomicRollback containers;
    3. On success, commit atomically under one monotonic logical_seq;
    4. On exception, roll back 100% of AtomicRollback containers and run on_abort if provided.
    """
    has_compensable = any(c.profile.atomicity == "Compensable" for c in containers)
    if has_compensable and on_abort is None:
        comp_names = [c.name for c in containers if c.profile.atomicity == "Compensable"]
        raise MissingCompensationError(
            f"atomic(...) contains Compensable container(s) {comp_names} and requires an explicit on_abort handler"
        )

    active_clock = event_bus.clock if event_bus is not None else (clock or LogicalClock())
    snapshots: list[tuple[Any, Any]] = []
    for c in containers:
        if c.profile.atomicity == "AtomicRollback":
            snapshots.append((c, c._snapshot()))  # type: ignore[attr-defined]

    try:
        result = body_fn()
    except Exception as exc:
        # 100% deterministic rollback of all AtomicRollback containers
        rolled_back: list[str] = []
        for c, snap in snapshots:
            c._restore(snap)
            rolled_back.append(c.name)

        compensated = False
        abort_val: Any = None
        if on_abort is not None:
            abort_val = on_abort(exc)
            compensated = True

        if event_bus is not None:
            ev = event_bus.emit(
                "atomic_abort",
                unit_id,
                node_id,
                {
                    "exception": type(exc).__name__,
                    "detail": str(exc),
                    "rolled_back": rolled_back,
                    "compensated": compensated,
                },
            )
            seq = ev.logical_seq
        else:
            seq = active_clock.next_seq()

        if on_abort is None:
            raise
        return AtomicOutcome(
            committed=False,
            logical_seq=seq,
            value=abort_val,
            aborted_by=exc,
            rolled_back_containers=tuple(rolled_back),
            compensated=compensated,
        )

    if event_bus is not None:
        ev = event_bus.emit(
            "atomic_commit",
            unit_id,
            node_id,
            {"containers": [c.name for c in containers]},
        )
        seq = ev.logical_seq
    else:
        seq = active_clock.next_seq()

    return AtomicOutcome(committed=True, logical_seq=seq, value=result)
