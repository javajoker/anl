"""
Layer 2 Orthogonal Tri-State Carrier ABI (Hit | Miss | Reject) &
Layer 3 Composable Carrier Topologies (OverlayChain & VerifyCascade — RFC-0003 Section 4).
Status: PROTOTYPE (subject to rewrite).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Generic, Literal, Protocol, TypeVar

InT = TypeVar("InT")
OutT = TypeVar("OutT")

CarrierLayer = Literal["L1_HARDCODE", "L2_KG_OVERLAY", "L3_SUBMATRIX", "L4_BASE_MODEL"]

LAYER_PRIORITY: dict[CarrierLayer, int] = {
    "L1_HARDCODE": 100,
    "L2_KG_OVERLAY": 200,
    "L3_SUBMATRIX": 300,
    "L4_BASE_MODEL": 400,
}


class CarrierRejectError(Exception):
    """Raised when a carrier returns explicit Reject (halting fallthrough immediately)."""

    def __init__(self, code: str, detail: str, provenance: CarrierProvenance) -> None:
        super().__init__(f"{code}: {detail} (layer={provenance.layer}, ref={provenance.ref})")
        self.code = code
        self.detail = detail
        self.provenance = provenance


class HallucinationDriftError(Exception):
    """Raised when VerifyCascade detects divergence between L3 primary carrier and L4 verifier."""

    def __init__(self, detail: str, primary_prov: CarrierProvenance, verifier_prov: CarrierProvenance) -> None:
        super().__init__(detail)
        self.primary_prov = primary_prov
        self.verifier_prov = verifier_prov


@dataclass(frozen=True)
class CarrierProvenance:
    ref: str
    layer: CarrierLayer
    version_hash: str


@dataclass(frozen=True)
class Hit(Generic[OutT]):
    value: OutT
    confidence: float
    provenance: CarrierProvenance
    kind: Literal["Hit"] = "Hit"


@dataclass(frozen=True)
class Miss:
    reason: str
    provenance: CarrierProvenance
    kind: Literal["Miss"] = "Miss"


@dataclass(frozen=True)
class Reject:
    code: str
    detail: str
    provenance: CarrierProvenance
    kind: Literal["Reject"] = "Reject"


CarrierResult = Hit[OutT] | Miss | Reject


class Carrier(Protocol[InT, OutT]):
    """Minimal orthogonal Layer 2 single-carrier ABI."""

    @property
    def provenance(self) -> CarrierProvenance: ...

    def invoke(self, inp: InT) -> CarrierResult[OutT]: ...


@dataclass
class FunctionCarrier(Generic[InT, OutT]):
    """Helper carrier adapter wrapping a Python callable."""

    provenance: CarrierProvenance
    fn: Callable[[InT, CarrierProvenance], CarrierResult[OutT]]

    def invoke(self, inp: InT) -> CarrierResult[OutT]:
        return self.fn(inp, self.provenance)


class OverlayChain(Generic[InT, OutT]):
    """
    Layer 3 Composable Topology: Strict Overlay Precedence (L1 > L2 > L3 > L4).
    - Guarantees minor L1/L2 hotfixes deterministically short-circuit major L3 weights on Hit or Reject.
    - Never silently blends conflicting layers.
    """

    def __init__(self, carriers: list[Carrier[InT, OutT]]) -> None:
        # Enforce deterministic L1 > L2 > L3 > L4 priority ordering
        self.carriers = sorted(carriers, key=lambda c: LAYER_PRIORITY[c.provenance.layer])

    def execute(self, inp: InT) -> tuple[Hit[OutT], list[CarrierProvenance]]:
        visited: list[CarrierProvenance] = []
        for carrier in self.carriers:
            visited.append(carrier.provenance)
            res = carrier.invoke(inp)
            if isinstance(res, Hit):
                return res, visited
            if isinstance(res, Reject):
                raise CarrierRejectError(res.code, res.detail, res.provenance)
            # Miss -> fall through deterministically to next priority layer
        raise CarrierRejectError(
            "E_OVERLAY_EXHAUSTED",
            "All carriers in OverlayChain returned Miss",
            self.carriers[-1].provenance if self.carriers else CarrierProvenance("<empty>", "L4_BASE_MODEL", "none"),
        )


class VerifyCascade(Generic[InT, OutT]):
    """
    Layer 3 Composable Topology: Primary compact L3 sub-model + conditional L4 verifier cross-check.
    When L3 confidence falls inside [low_conf, high_conf) gray zone, invokes verifier;
    raises HallucinationDriftError if outputs disagree.
    """

    def __init__(
        self,
        primary: Carrier[InT, OutT],
        verifier: Carrier[InT, OutT],
        *,
        gray_zone: tuple[float, float] = (0.65, 0.85),
        comparator: Callable[[OutT, OutT], bool] | None = None,
    ) -> None:
        self.primary = primary
        self.verifier = verifier
        self.gray_zone = gray_zone
        self.comparator = comparator or (lambda a, b: a == b)

    def execute(self, inp: InT) -> tuple[Hit[OutT], bool]:
        res = self.primary.invoke(inp)
        if isinstance(res, Reject):
            raise CarrierRejectError(res.code, res.detail, res.provenance)
        if isinstance(res, Miss):
            vres = self.verifier.invoke(inp)
            if isinstance(vres, Hit):
                return vres, True
            raise CarrierRejectError("E_CASCADE_MISS", "Both primary and verifier missed", self.verifier.provenance)

        lo, hi = self.gray_zone
        if lo <= res.confidence < hi:
            vres = self.verifier.invoke(inp)
            if isinstance(vres, Reject):
                raise CarrierRejectError(vres.code, vres.detail, vres.provenance)
            if isinstance(vres, Miss):
                raise HallucinationDriftError("Verifier returned Miss on gray-zone primary Hit", res.provenance, vres.provenance)
            if not self.comparator(res.value, vres.value):
                raise HallucinationDriftError(
                    f"Primary ({res.value!r}) diverged from verifier ({vres.value!r})",
                    res.provenance,
                    vres.provenance,
                )
            return res, True
        return res, False
