"""Tests for the trustmark-score issuer.

These tests construct ``AuditResult`` instances directly (bypassing the
unimplemented ``evi.audit`` scorer) and verify the gate-logic behavior of
``trustmark_score.issue``.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from uuid import uuid4

import pytest

from evi.types import (
    AuditResult,
    AutoFailCheck,
    AxisName,
    AxisScore,
    SurfaceDetection,
    Tier,
)

from trustmark_score import issue
from trustmark_score.issuer import evi_tier_to_issued_tier
from trustmark_score.types import GateName, IssuedTier


def _make_axis(
    axis: AxisName,
    score: int,
    *,
    bronze: int | None = None,
    silver: int | None = None,
    gold: int | None = None,
    max_score: int = 20,
) -> AxisScore:
    return AxisScore(
        axis=axis,
        score=score,
        max_score=max_score,
        minimum_for_bronze=bronze,
        minimum_for_silver=silver,
        minimum_for_gold=gold,
    )


def _make_result(
    *,
    overall: int,
    axes: dict[AxisName, AxisScore] | None = None,
    auto_fails: list[AutoFailCheck] | None = None,
) -> AuditResult:
    return AuditResult(
        domain="example.com",
        score=overall,
        tier=Tier.NONE,  # input audit's tier doesn't matter for issuance
        axis_scores=axes
        or {
            AxisName.DISCOVERABILITY: _make_axis(
                AxisName.DISCOVERABILITY, 13, bronze=10, silver=12, gold=13, max_score=15
            ),
            AxisName.IDENTITY: _make_axis(
                AxisName.IDENTITY, 12, bronze=8, silver=10, gold=12, max_score=15
            ),
            AxisName.AUTHORITY: _make_axis(
                AxisName.AUTHORITY, 12, silver=8, gold=12, max_score=15
            ),
            AxisName.COMMERCIAL_READABILITY: _make_axis(
                AxisName.COMMERCIAL_READABILITY,
                16,
                silver=12,
                gold=16,
                max_score=20,
            ),
            AxisName.COMMERCE_PLUMBING: _make_axis(
                AxisName.COMMERCE_PLUMBING, 0, max_score=15
            ),
            AxisName.AGENT_PROTOCOL_SURFACE: _make_axis(
                AxisName.AGENT_PROTOCOL_SURFACE, 12, gold=12, max_score=20
            ),
        },
        surfaces=[],
        auto_fail_checks=auto_fails or [],
        methodology_version="evi-v2.0-draft",
        detection_run_id=str(uuid4()),
        audited_at=datetime.now(timezone.utc),
    )


def test_issue_rejects_non_audit_result():
    with pytest.raises(TypeError):
        issue("not an AuditResult")  # type: ignore[arg-type]


def test_issue_returns_gold_when_all_gates_pass():
    result = issue(_make_result(overall=88))
    assert result.tier == IssuedTier.GOLD
    assert result.passed_all_gates


def test_issue_returns_silver_when_overall_below_gold():
    result = issue(_make_result(overall=72))
    assert result.tier == IssuedTier.SILVER


def test_issue_returns_bronze_when_overall_below_silver():
    audit = _make_result(overall=55)
    # Bronze only constrains Discoverability ≥10 and Identity ≥8 — already met
    result = issue(audit)
    assert result.tier == IssuedTier.BRONZE


def test_issue_returns_none_when_overall_below_bronze():
    result = issue(_make_result(overall=42))
    assert result.tier == IssuedTier.NONE
    assert any(g.gate == GateName.OVERALL_SCORE and not g.passed for g in result.gates)


def test_auto_fail_blocks_any_tier():
    auto_fail = AutoFailCheck(name="expired_ssl", triggered=True, detail="cert expired")
    result = issue(_make_result(overall=95, auto_fails=[auto_fail]))
    assert result.tier == IssuedTier.NONE
    assert any(
        g.gate == GateName.AUTO_FAIL and not g.passed and "expired_ssl" in g.detail
        for g in result.gates
    )


def test_axis_minimum_failure_downgrades_tier():
    """Site has 88 overall (Gold-eligible) but Authority is only 7 (below Gold's 12 + Silver's 8).
    Expected: downgrade to Bronze (Gold fails Authority + Silver also fails Authority)."""
    base = _make_result(overall=88)
    weak_authority_axes = dict(base.axis_scores)
    weak_authority_axes[AxisName.AUTHORITY] = replace(
        base.axis_scores[AxisName.AUTHORITY], score=7
    )
    audit = replace(base, axis_scores=weak_authority_axes)
    result = issue(audit)
    assert result.tier == IssuedTier.BRONZE
    assert any("Downgraded" in r for r in result.reasons)


def test_evi_tier_to_issued_tier_mapping():
    assert evi_tier_to_issued_tier(Tier.GOLD) == IssuedTier.GOLD
    assert evi_tier_to_issued_tier(Tier.SILVER) == IssuedTier.SILVER
    assert evi_tier_to_issued_tier(Tier.BRONZE) == IssuedTier.BRONZE
    assert evi_tier_to_issued_tier(Tier.NONE) == IssuedTier.NONE
