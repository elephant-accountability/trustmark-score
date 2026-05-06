"""Trustmark issuer — applies gate logic to an EVI audit result.

Pre-release scaffold. The public ``issue`` function is implemented; the gate
logic mirrors ``trustmark/spec/trustmark-v2.md`` and ``evi/spec/thresholds.md``.

This package returns a self-attested-style result. Real Trustmark certs are
issued server-side at Elephant Accountability with a signed manifest, a
verification URL, and a generated cert ID. This package's ``IssuanceResult``
includes a ``badge_url`` only when called from within the issuance pipeline
(callers outside the pipeline get ``None``).
"""

from __future__ import annotations

from datetime import datetime, timezone

from evi.types import AuditResult, Tier

from trustmark_score.types import (
    GateDecision,
    GateName,
    IssuanceResult,
    IssuedTier,
)

SPEC_VERSION = "trustmark-v2.0-draft"


def issue(audit_result: AuditResult) -> IssuanceResult:
    """Apply Trustmark gate logic to an EVI audit result.

    Args:
        audit_result: An ``AuditResult`` from ``evi.audit``.

    Returns:
        An ``IssuanceResult`` with the issued tier (or NONE) and a reasons trail.

    Raises:
        TypeError: when ``audit_result`` is not an ``AuditResult``.
    """
    if not isinstance(audit_result, AuditResult):
        raise TypeError(
            f"audit_result must be an evi.AuditResult; got {type(audit_result).__name__}"
        )

    gates: list[GateDecision] = []
    reasons: list[str] = []

    auto_fail_gate = _check_auto_fail(audit_result)
    gates.append(auto_fail_gate)
    if not auto_fail_gate.passed:
        reasons.append(f"Auto-fail triggered: {auto_fail_gate.detail}")
        return IssuanceResult(
            tier=IssuedTier.NONE,
            gates=gates,
            reasons=reasons,
            spec_version=SPEC_VERSION,
            issued_at=datetime.now(timezone.utc),
        )

    candidate_tier = _candidate_tier_from_overall(audit_result.score)
    overall_gate = GateDecision(
        gate=GateName.OVERALL_SCORE,
        passed=candidate_tier != IssuedTier.NONE,
        detail=f"overall score {audit_result.score} → {candidate_tier.value}",
    )
    gates.append(overall_gate)
    reasons.append(overall_gate.detail)

    final_tier = _downgrade_for_axis_minimums(candidate_tier, audit_result, gates, reasons)

    return IssuanceResult(
        tier=final_tier,
        gates=gates,
        reasons=reasons,
        spec_version=SPEC_VERSION,
        issued_at=datetime.now(timezone.utc),
    )


def _check_auto_fail(audit_result: AuditResult) -> GateDecision:
    triggered = [c for c in audit_result.auto_fail_checks if c.triggered]
    if triggered:
        names = ", ".join(c.name for c in triggered)
        return GateDecision(gate=GateName.AUTO_FAIL, passed=False, detail=names)
    return GateDecision(gate=GateName.AUTO_FAIL, passed=True, detail="no auto-fail conditions")


def _candidate_tier_from_overall(score: int) -> IssuedTier:
    if score >= 85:
        return IssuedTier.GOLD
    if score >= 70:
        return IssuedTier.SILVER
    if score >= 50:
        return IssuedTier.BRONZE
    return IssuedTier.NONE


def _downgrade_for_axis_minimums(
    candidate: IssuedTier,
    audit_result: AuditResult,
    gates: list[GateDecision],
    reasons: list[str],
) -> IssuedTier:
    """Walk down from the candidate tier until axis minimums all pass."""
    tier_order = [IssuedTier.GOLD, IssuedTier.SILVER, IssuedTier.BRONZE, IssuedTier.NONE]
    candidate_idx = tier_order.index(candidate)

    for tier in tier_order[candidate_idx:]:
        if tier == IssuedTier.NONE:
            gates.append(
                GateDecision(
                    gate=GateName.AXIS_MINIMUM,
                    passed=False,
                    detail="no tier achievable after axis-minimum check",
                )
            )
            reasons.append("Axis minimums failed at every tier; site is not certifiable")
            return IssuedTier.NONE

        failures = _axis_minimum_failures(tier, audit_result)
        if not failures:
            if tier != candidate:
                reasons.append(
                    f"Downgraded from {candidate.value} to {tier.value} due to axis minimums"
                )
            gates.append(
                GateDecision(
                    gate=GateName.AXIS_MINIMUM,
                    passed=True,
                    detail=f"all axis minimums met at {tier.value}",
                )
            )
            return tier

        gates.append(
            GateDecision(
                gate=GateName.AXIS_MINIMUM,
                passed=False,
                detail=f"{tier.value} axis-minimum failures: {', '.join(failures)}",
            )
        )

    return IssuedTier.NONE


def _axis_minimum_failures(tier: IssuedTier, audit_result: AuditResult) -> list[str]:
    """Return list of axis names that fail the minimum for ``tier``."""
    attr_for_tier = {
        IssuedTier.BRONZE: "minimum_for_bronze",
        IssuedTier.SILVER: "minimum_for_silver",
        IssuedTier.GOLD: "minimum_for_gold",
    }.get(tier)
    if attr_for_tier is None:
        return []

    failures: list[str] = []
    for axis_name, axis_score in audit_result.axis_scores.items():
        minimum = getattr(axis_score, attr_for_tier)
        if minimum is not None and axis_score.score < minimum:
            failures.append(f"{axis_name.value} ({axis_score.score} < {minimum})")
    return failures


# Compatibility alias for the Tier enum from evi (issuance maps EVI Tier → IssuedTier).
def evi_tier_to_issued_tier(tier: Tier) -> IssuedTier:
    """Map an evi.Tier value to a trustmark_score.IssuedTier value."""
    return {
        Tier.BRONZE: IssuedTier.BRONZE,
        Tier.SILVER: IssuedTier.SILVER,
        Tier.GOLD: IssuedTier.GOLD,
        Tier.NONE: IssuedTier.NONE,
    }[tier]


__all__ = ["issue", "SPEC_VERSION", "evi_tier_to_issued_tier"]
