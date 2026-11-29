"""
Open 4-Axis Memory Capability Trait Registry & Foundational Memory Containers (RFC-0004 Sections 1-2).
Containers: ExactStore, TraceLog, WorkingBuffer (enforcing L_eff), SemanticMemory (Compensable),
plus open registry for future LatentMemory / custom .yaanlp memory types.
Status: PROTOTYPE (subject to rewrite).
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any, Generic, Literal, Protocol, TypeVar

K = TypeVar("K")
V = TypeVar("V")
T = TypeVar("T")


class BoundExceededError(Exception):
    """Standard YAANL functional exception raised when WorkingBuffer exceeds L_eff capacity."""


@dataclass(frozen=True)
class MemoryTraitProfile:
    """Open 4-Axis Memory Capability Profile (RFC-0004 Section 1)."""

    name: str
    fidelity: str  # "Lossless" | "BoundedLossy" | "LatentOpaque"
    representation: str  # "Symbolic" | "IndexGraph" | "TensorParametric"
    mutability: str  # "AppendOnly" | "VersionedMVCC" | "BoundedEvicting" | "TemporalDecaying"
    atomicity: str  # "AtomicRollback" | "Compensable" | "CRDTConvergent"
    extra_bounds: dict[str, Any] = field(default_factory=dict)


class MemoryTraitRegistry:
    """Extensible open registry allowing .yaanlp packages to register future AI memory traits."""

    def __init__(self) -> None:
        self._traits: dict[str, MemoryTraitProfile] = {
            "ExactStore": MemoryTraitProfile("ExactStore", "Lossless", "Symbolic", "VersionedMVCC", "AtomicRollback"),
            "TraceLog": MemoryTraitProfile("TraceLog", "Lossless", "Symbolic", "AppendOnly", "AtomicRollback"),
            "WorkingBuffer": MemoryTraitProfile("WorkingBuffer", "Lossless", "Symbolic", "BoundedEvicting", "AtomicRollback"),
            "SemanticMemory": MemoryTraitProfile("SemanticMemory", "BoundedLossy", "IndexGraph", "VersionedMVCC", "Compensable"),
            "GraphMemory": MemoryTraitProfile("GraphMemory", "BoundedLossy", "IndexGraph", "VersionedMVCC", "Compensable"),
            "LatentMemory": MemoryTraitProfile("LatentMemory", "LatentOpaque", "TensorParametric", "VersionedMVCC", "AtomicRollback"),
        }

    def register(self, profile: MemoryTraitProfile) -> None:
        self._traits[profile.name] = profile

    def get(self, name: str) -> MemoryTraitProfile:
        if name not in self._traits:
            raise KeyError(f"Unregistered memory trait: {name}")
        return self._traits[name]

    def list_traits(self) -> list[str]:
        return sorted(self._traits.keys())


class MemoryContainer(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def profile(self) -> MemoryTraitProfile: ...


class RollbackableContainer(MemoryContainer, Protocol):
    def _snapshot(self) -> Any: ...
    def _restore(self, snapshot: Any) -> None: ...


class ExactStore(Generic[K, V]):
    """100% bit-exact lossless key-value store with MVCC snapshot & atomic rollback."""

    def __init__(self, name: str) -> None:
        self._name = name
        self._profile = MemoryTraitProfile("ExactStore", "Lossless", "Symbolic", "VersionedMVCC", "AtomicRollback")
        self._data: dict[K, V] = {}
        self._version: int = 0

    @property
    def name(self) -> str:
        return self._name

    @property
    def profile(self) -> MemoryTraitProfile:
        return self._profile

    @property
    def version(self) -> int:
        return self._version

    def read(self, key: K) -> V | None:
        return copy.deepcopy(self._data.get(key))

    def write(self, key: K, value: V) -> None:
        self._data[key] = copy.deepcopy(value)
        self._version += 1

    def delete(self, key: K) -> bool:
        if key in self._data:
            del self._data[key]
            self._version += 1
            return True
        return False

    def keys(self) -> list[K]:
        return list(self._data.keys())

    def _snapshot(self) -> tuple[dict[K, V], int]:
        return copy.deepcopy(self._data), self._version

    def _restore(self, snapshot: tuple[dict[K, V], int]) -> None:
        self._data, self._version = copy.deepcopy(snapshot[0]), snapshot[1]


@dataclass(frozen=True)
class TraceEntry(Generic[T]):
    logical_seq: int
    unit_id: str
    node_id: str
    payload: T


class TraceLog(Generic[T]):
    """100% bit-exact append-only immutable execution log supporting transactional staging."""

    def __init__(self, name: str) -> None:
        self._name = name
        self._profile = MemoryTraitProfile("TraceLog", "Lossless", "Symbolic", "AppendOnly", "AtomicRollback")
        self._entries: list[TraceEntry[T]] = []

    @property
    def name(self) -> str:
        return self._name

    @property
    def profile(self) -> MemoryTraitProfile:
        return self._profile

    def append(self, payload: T, *, logical_seq: int = 0, unit_id: str = "", node_id: str = "") -> TraceEntry[T]:
        entry = TraceEntry(logical_seq=logical_seq, unit_id=unit_id, node_id=node_id, payload=copy.deepcopy(payload))
        self._entries.append(entry)
        return entry

    def entries(self) -> tuple[TraceEntry[T], ...]:
        return tuple(self._entries)

    def __len__(self) -> int:
        return len(self._entries)

    def _snapshot(self) -> list[TraceEntry[T]]:
        return copy.deepcopy(self._entries)

    def _restore(self, snapshot: list[TraceEntry[T]]) -> None:
        self._entries = copy.deepcopy(snapshot)


class WorkingBuffer(Generic[T]):
    """
    Bounded in-model working context explicitly anchored to target L_eff(M).
    Silent lossy summarization is strictly forbidden (RFC-0004 Section 2).
    """

    def __init__(
        self,
        name: str,
        *,
        l_eff_capacity: int,
        overflow_policy: Literal["RaiseBoundExceeded", "EvictOldest"] = "RaiseBoundExceeded",
    ) -> None:
        if l_eff_capacity <= 0:
            raise ValueError("l_eff_capacity must be positive")
        self._name = name
        self.l_eff_capacity = l_eff_capacity
        self.overflow_policy = overflow_policy
        self._profile = MemoryTraitProfile(
            "WorkingBuffer",
            "Lossless",
            "Symbolic",
            "BoundedEvicting",
            "AtomicRollback",
            extra_bounds={"l_eff_capacity": l_eff_capacity, "overflow_policy": overflow_policy},
        )
        self._items: list[T] = []

    @property
    def name(self) -> str:
        return self._name

    @property
    def profile(self) -> MemoryTraitProfile:
        return self._profile

    def push(self, item: T) -> None:
        if len(self._items) >= self.l_eff_capacity:
            if self.overflow_policy == "RaiseBoundExceeded":
                raise BoundExceededError(
                    f"WorkingBuffer '{self._name}' reached L_eff capacity ({self.l_eff_capacity})"
                )
            self._items.pop(0)
        self._items.append(copy.deepcopy(item))

    def items(self) -> tuple[T, ...]:
        return tuple(self._items)

    def __len__(self) -> int:
        return len(self._items)

    def _snapshot(self) -> list[T]:
        return copy.deepcopy(self._items)

    def _restore(self, snapshot: list[T]) -> None:
        self._items = copy.deepcopy(snapshot)


@dataclass(frozen=True)
class ScoredHit(Generic[V]):
    key: str
    value: V
    score: float
    source_ref: str


class SemanticMemory(Generic[V]):
    """
    Mock external BoundedLossy / Compensable semantic store (RFC-0004 Section 2).
    Exposes explicit capability bounds (recall_at_k_bound, embedding_model_hash, index_hash).
    Cannot roll back automatically inside atomic(...); requires explicit on_abort compensation.
    """

    def __init__(
        self,
        name: str,
        *,
        recall_at_k_bound: float = 0.92,
        embedding_model_hash: str = "sha256:embed_v1",
        index_hash: str = "sha256:idx_v1",
    ) -> None:
        self._name = name
        self.recall_at_k_bound = recall_at_k_bound
        self.embedding_model_hash = embedding_model_hash
        self.index_hash = index_hash
        self._profile = MemoryTraitProfile(
            "SemanticMemory",
            "BoundedLossy",
            "IndexGraph",
            "VersionedMVCC",
            "Compensable",
            extra_bounds={
                "recall_at_k_bound": recall_at_k_bound,
                "embedding_model_hash": embedding_model_hash,
                "index_hash": index_hash,
            },
        )
        self._records: dict[str, tuple[str, V]] = {}

    @property
    def name(self) -> str:
        return self._name

    @property
    def profile(self) -> MemoryTraitProfile:
        return self._profile

    def upsert(self, key: str, text_index: str, value: V) -> None:
        self._records[key] = (text_index, copy.deepcopy(value))

    def remove(self, key: str) -> bool:
        return self._records.pop(key, None) is not None

    def query(self, query_text: str, top_k: int = 3) -> list[ScoredHit[V]]:
        q_tokens = set(query_text.lower().split())
        hits: list[ScoredHit[V]] = []
        for k, (txt, val) in self._records.items():
            t_tokens = set(txt.lower().split())
            overlap = len(q_tokens & t_tokens)
            denom = max(1, len(q_tokens | t_tokens))
            score = overlap / denom
            if score > 0.0:
                hits.append(ScoredHit(key=k, value=copy.deepcopy(val), score=score, source_ref=f"{self._name}:{k}"))
        hits.sort(key=lambda h: (-h.score, h.key))
        return hits[:top_k]

    def __len__(self) -> int:
        return len(self._records)
