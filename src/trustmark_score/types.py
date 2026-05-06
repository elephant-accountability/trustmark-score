"""Type definitions for trustmark-score.

These dataclasses are the public interface. They are stable across minor
versions; breaking changes bump the major version.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class IssuedTier(str, Enum):
    """Trustmark issuance outcomes."""

    BRONZE = "bronze"
    SILVER = "silver"
    GOLD = "gold"
    NONE = "none"


class GateName(str, Enum):
    """The three gate categories applied during issuance."""

    OVERALL_SCORE = "overall_score"
    AXIS_MINIMUM = "axis_minimum"
    AUTO_FAIL = "auto_fail"


@dataclass(frozen=True)
class GateDecision:
    """The result of a single gate check during issuance."""

    gate: GateName
    passed: bool
    detail: str = ""


@dataclass(frozen=True)
class IssuanceResult:
    """The full result of running Trustmark gate logic against an EVI audit.

    Returned by ``trustmark_score.issue(audit_result)``.
    """

    tier: IssuedTier
    gates: list[GateDecision]
    reasons: list[str]  # human-readable summary of why this tier was issued
    spec_version: str
    issued_at: datetime
    badge_url: str | None = field(default=None)  # populated only for non-NONE tiers
    verify_url: str | None = field(default=None)  # populated by issuance pipeline only

    @property
    def passed_all_gates(self) -> bool:
        return all(g.passed for g in self.gates)
