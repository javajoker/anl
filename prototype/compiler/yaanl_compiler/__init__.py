"""
YAANL Hybrid AOT Compiler Prototype (Layer 2: RFC-0003, RFC-0006).
Status: PROTOTYPE (explicitly experimental; subject to rewrite).
"""

from .bundler import BUNDLE_VERSION, BuildOutput, build_tier_a_bundle
from .carrier_abi import (
    Carrier,
    CarrierProvenance,
    CarrierRejectError,
    CarrierResult,
    FunctionCarrier,
    HallucinationDriftError,
    Hit,
    Miss,
    OverlayChain,
    Reject,
    VerifyCascade,
)
from .rust_lowering import LoweringError, lower_tier_a_to_rust

__all__ = [
    "BUNDLE_VERSION",
    "BuildOutput",
    "Carrier",
    "CarrierProvenance",
    "CarrierRejectError",
    "CarrierResult",
    "FunctionCarrier",
    "HallucinationDriftError",
    "Hit",
    "LoweringError",
    "Miss",
    "OverlayChain",
    "Reject",
    "VerifyCascade",
    "build_tier_a_bundle",
    "lower_tier_a_to_rust",
]
