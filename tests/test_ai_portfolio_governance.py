"""Unit tests for Enterprise AI Portfolio Governance & Process-Mining Value Engine."""

from __future__ import annotations

from backend.scoring.ai_portfolio_governance import (
    AiUseCaseProposal,
    ModelGovernanceControls,
    ProcessMiningBottleneck,
    audit_governance_controls,
    benchmark_governance_detection,
    estimate_annual_value,
    evaluate_naive_baseline,
    evaluate_portfolio_roadmap,
)


def _compliant_proposal(use_case_id: str = "uc-forecast-1") -> AiUseCaseProposal:
    return AiUseCaseProposal(
        use_case_id=use_case_id,
        title="Supply Demand ML Forecast",
        modality="ml_forecasting",
        bottleneck=ProcessMiningBottleneck(
            workflow_id="sap-order-to-cash",
            step_name="manual_allocation_review",
            monthly_volume=1000,
            median_cycle_hours=0.5,
            rework_rate=0.2,
            hourly_cost=80.0,
        ),
        governance=ModelGovernanceControls(
            privacy_dpia_approved=True,
            pii_redacted_in_prompts=True,
            security_rbac_enforced=True,
            ethics_bias_audited=True,
            human_override_enabled=True,
            drift_psi=0.08,
            champion_model_version="v2.1.0",
            rollback_target_version="v2.0.3",
        ),
        expected_cycle_reduction_ratio=0.5,
        expected_rework_reduction_ratio=0.5,
        implementation_cost=60000.0,
        annual_run_cost=20000.0,
    )


def test_compliant_use_case_value_and_approval() -> None:
    p = _compliant_proposal()
    gross, net, roi, payback = estimate_annual_value(p)
    assert gross == 288000.0
    assert net == 208000.0
    assert roi == 3.6
    assert payback == 3.3

    report = evaluate_portfolio_roadmap([p])
    assert report.approved_count == 1
    assert report.blocked_count == 0
    assert report.total_approved_net_value == 208000.0
    assert report.ranked_use_cases[0].approved_for_production is True


def test_governance_controls_flag_all_violations() -> None:
    p = AiUseCaseProposal(
        use_case_id="uc-unsafe-genai",
        title="Unvetted GenAI Assistant",
        modality="genai",
        bottleneck=ProcessMiningBottleneck("wf-1", "triage", 500, 0.4, 0.1, 75.0),
        governance=ModelGovernanceControls(
            privacy_dpia_approved=False,
            pii_redacted_in_prompts=False,
            security_rbac_enforced=False,
            ethics_bias_audited=False,
            human_override_enabled=False,
            drift_psi=0.41,
            champion_model_version="v1.0.0",
            rollback_target_version="",
        ),
        expected_cycle_reduction_ratio=0.6,
        expected_rework_reduction_ratio=0.4,
        implementation_cost=10000.0,
        annual_run_cost=5000.0,
    )
    codes = {f.code for f in audit_governance_controls(p)}
    assert codes == {
        "PRIVACY_DPIA_MISSING",
        "UNREDACTED_PII_RISK",
        "SECURITY_RBAC_DISABLED",
        "ETHICS_AUDIT_INCOMPLETE",
        "HUMAN_OVERRIDE_MISSING",
        "MODEL_DRIFT_PSI_EXCEEDED",
        "LIFECYCLE_ROLLBACK_MISSING",
    }


def test_zero_savings_and_roadmap_ranking_vs_baseline() -> None:
    safe_high_roi = _compliant_proposal("uc-safe")
    unsafe_high_roi = AiUseCaseProposal(
        use_case_id="uc-unsafe",
        title="Unprotected Portal Copilot",
        modality="genai",
        bottleneck=safe_high_roi.bottleneck,
        governance=ModelGovernanceControls(
            privacy_dpia_approved=False,
            pii_redacted_in_prompts=True,
            security_rbac_enforced=False,
            ethics_bias_audited=True,
            human_override_enabled=True,
            drift_psi=0.05,
            champion_model_version="v1.2.0",
            rollback_target_version="v1.1.0",
        ),
        expected_cycle_reduction_ratio=0.8,
        expected_rework_reduction_ratio=0.5,
        implementation_cost=15000.0,
        annual_run_cost=5000.0,
    )
    zero_roi = AiUseCaseProposal(
        use_case_id="uc-zero",
        title="Zero Volume Workflow",
        modality="intelligent_automation",
        bottleneck=ProcessMiningBottleneck("wf-0", "idle", 0, 1.0, 0.0, 50.0),
        governance=safe_high_roi.governance,
        expected_cycle_reduction_ratio=0.5,
        expected_rework_reduction_ratio=0.0,
        implementation_cost=10000.0,
        annual_run_cost=1000.0,
    )
    assert estimate_annual_value(zero_roi)[3] == 999.0
    assert evaluate_naive_baseline(unsafe_high_roi).approved_for_production is True

    bench = benchmark_governance_detection([unsafe_high_roi, zero_roi])
    assert bench == {"total": 2, "baseline_blocked": 1, "governed_blocked": 1}

    report = evaluate_portfolio_roadmap([unsafe_high_roi, zero_roi, safe_high_roi])
    assert report.ranked_use_cases[0].use_case_id == "uc-safe"
    assert report.approved_count == 1
    assert report.blocked_count == 2
