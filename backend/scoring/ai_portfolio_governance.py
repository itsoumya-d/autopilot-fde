"""Enterprise Process Mining, AI/GenAI Use-Case Value Prioritization & Model Governance Engine.

Evaluates analytics, machine learning, generative AI, and intelligent automation
initiatives on process-mining cycle-time impact, measurable commercial ROI, and
production AI governance controls (privacy, security, fairness/ethics, model
lifecycle drift & rollback readiness).
"""

from __future__ import annotations

import time
from collections.abc import Sequence
from dataclasses import dataclass, field


@dataclass(frozen=True)
class ProcessMiningBottleneck:
    """Process-mining trace metrics for an enterprise operational workflow."""

    workflow_id: str
    step_name: str
    monthly_volume: int
    median_cycle_hours: float
    rework_rate: float
    hourly_cost: float


@dataclass(frozen=True)
class ModelGovernanceControls:
    """Privacy, security, ethics, and model-lifecycle governance posture."""

    privacy_dpia_approved: bool
    pii_redacted_in_prompts: bool
    security_rbac_enforced: bool
    ethics_bias_audited: bool
    human_override_enabled: bool
    drift_psi: float
    champion_model_version: str
    rollback_target_version: str


@dataclass(frozen=True)
class AiUseCaseProposal:
    """Candidate analytics, ML, GenAI, or intelligent automation initiative."""

    use_case_id: str
    title: str
    modality: str  # "genai" | "ml_forecasting" | "process_intelligence" | "intelligent_automation"
    bottleneck: ProcessMiningBottleneck
    governance: ModelGovernanceControls
    expected_cycle_reduction_ratio: float
    expected_rework_reduction_ratio: float
    implementation_cost: float
    annual_run_cost: float
    max_psi_threshold: float = 0.25


@dataclass(frozen=True)
class GovernanceFinding:
    """Deterministic privacy, security, ethics, or lifecycle compliance gap."""

    code: str
    severity: str
    use_case_id: str
    detail: str


@dataclass(frozen=True)
class EvaluatedUseCase:
    """Scored commercial value realization and governance assessment."""

    use_case_id: str
    title: str
    modality: str
    approved_for_production: bool
    annual_gross_savings: float
    annual_net_value: float
    roi_multiple: float
    payback_months: float
    priority_score: float
    findings: tuple[GovernanceFinding, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class RoadmapEvaluationReport:
    """Portfolio prioritization summary and baseline-vs-governed benchmark."""

    ranked_use_cases: tuple[EvaluatedUseCase, ...]
    approved_count: int
    blocked_count: int
    total_approved_net_value: float
    latency_ms: float


def estimate_annual_value(proposal: AiUseCaseProposal) -> tuple[float, float, float, float]:
    """Compute annual gross savings, net value, ROI multiple, and payback months."""
    b = proposal.bottleneck
    cycle_cut = min(max(proposal.expected_cycle_reduction_ratio, 0.0), 0.9)
    rework_cut = min(max(proposal.expected_rework_reduction_ratio, 0.0), 0.9)

    annual_cases = max(0, b.monthly_volume) * 12.0
    baseline_hours = annual_cases * max(0.0, b.median_cycle_hours)
    rework_hours = baseline_hours * min(max(b.rework_rate, 0.0), 1.0)
    saved_hours = (baseline_hours * cycle_cut) + (rework_hours * rework_cut)

    gross_savings = round(saved_hours * max(0.0, b.hourly_cost), 2)
    total_year_cost = max(0.0, proposal.implementation_cost) + max(0.0, proposal.annual_run_cost)
    net_value = round(gross_savings - total_year_cost, 2)
    roi_multiple = round(gross_savings / max(total_year_cost, 1.0), 2)
    monthly_gross = gross_savings / 12.0
    payback_months = round(total_year_cost / monthly_gross, 1) if monthly_gross > 0 else 999.0
    return gross_savings, net_value, roi_multiple, payback_months


def audit_governance_controls(proposal: AiUseCaseProposal) -> list[GovernanceFinding]:
    """Validate privacy, security, ethics/override, and model lifecycle controls."""
    g = proposal.governance
    findings: list[GovernanceFinding] = []

    if not g.privacy_dpia_approved:
        findings.append(
            GovernanceFinding(
                code="PRIVACY_DPIA_MISSING",
                severity="critical",
                use_case_id=proposal.use_case_id,
                detail="Privacy impact assessment (DPIA) sign-off is required prior to rollout.",
            )
        )
    if not g.pii_redacted_in_prompts:
        findings.append(
            GovernanceFinding(
                code="UNREDACTED_PII_RISK",
                severity="critical",
                use_case_id=proposal.use_case_id,
                detail="Structured PII/grower-record scrubbing must be enabled in prompts and features.",
            )
        )
    if not g.security_rbac_enforced:
        findings.append(
            GovernanceFinding(
                code="SECURITY_RBAC_DISABLED",
                severity="critical",
                use_case_id=proposal.use_case_id,
                detail="Role-based access control on ERP/analytics datasets is missing.",
            )
        )
    if not g.ethics_bias_audited:
        findings.append(
            GovernanceFinding(
                code="ETHICS_AUDIT_INCOMPLETE",
                severity="high",
                use_case_id=proposal.use_case_id,
                detail="Fairness and ethical risk evaluation has not passed review.",
            )
        )
    if not g.human_override_enabled:
        findings.append(
            GovernanceFinding(
                code="HUMAN_OVERRIDE_MISSING",
                severity="high",
                use_case_id=proposal.use_case_id,
                detail="Automated decisions lack bounded human-in-the-loop override controls.",
            )
        )
    if g.drift_psi > proposal.max_psi_threshold:
        findings.append(
            GovernanceFinding(
                code="MODEL_DRIFT_PSI_EXCEEDED",
                severity="high",
                use_case_id=proposal.use_case_id,
                detail=f"Population stability index {g.drift_psi:.2f} exceeds {proposal.max_psi_threshold:.2f}.",
            )
        )
    if not g.rollback_target_version.strip():
        findings.append(
            GovernanceFinding(
                code="LIFECYCLE_ROLLBACK_MISSING",
                severity="medium",
                use_case_id=proposal.use_case_id,
                detail="Model lifecycle registry lacks a validated fallback version.",
            )
        )
    return findings


def evaluate_naive_baseline(proposal: AiUseCaseProposal) -> EvaluatedUseCase:
    """Naive value-only prioritization ignoring AI privacy, security, ethics, and drift."""
    gross, net, roi, payback = estimate_annual_value(proposal)
    return EvaluatedUseCase(
        use_case_id=proposal.use_case_id,
        title=proposal.title,
        modality=proposal.modality,
        approved_for_production=net > 0,
        annual_gross_savings=gross,
        annual_net_value=net,
        roi_multiple=roi,
        payback_months=payback,
        priority_score=round(roi * 10.0, 2),
        findings=(),
    )


def evaluate_portfolio_roadmap(proposals: Sequence[AiUseCaseProposal]) -> RoadmapEvaluationReport:
    """Prioritize enterprise analytics/AI roadmap with measurable ROI and governance gates."""
    t0 = time.perf_counter()
    evaluated: list[EvaluatedUseCase] = []
    for p in proposals:
        gross, net, roi, payback = estimate_annual_value(p)
        findings = audit_governance_controls(p)
        approved = len(findings) == 0 and net > 0
        governance_bonus = 25.0 if len(findings) == 0 else 0.0
        priority_score = round((roi * 10.0) + governance_bonus + (min(net, 500000.0) / 10000.0), 2)
        evaluated.append(
            EvaluatedUseCase(
                use_case_id=p.use_case_id,
                title=p.title,
                modality=p.modality,
                approved_for_production=approved,
                annual_gross_savings=gross,
                annual_net_value=net,
                roi_multiple=roi,
                payback_months=payback,
                priority_score=priority_score,
                findings=tuple(findings),
            )
        )

    evaluated.sort(key=lambda x: (not x.approved_for_production, -x.priority_score, x.use_case_id))
    approved_items = [u for u in evaluated if u.approved_for_production]
    total_net = round(sum(u.annual_net_value for u in approved_items), 2)
    return RoadmapEvaluationReport(
        ranked_use_cases=tuple(evaluated),
        approved_count=len(approved_items),
        blocked_count=len(evaluated) - len(approved_items),
        total_approved_net_value=total_net,
        latency_ms=round((time.perf_counter() - t0) * 1000.0, 4),
    )


def benchmark_governance_detection(proposals: Sequence[AiUseCaseProposal]) -> dict[str, int]:
    """Compare unsafe initiatives blocked by naive ROI-only baseline vs governed engine."""
    baseline_blocked = 0
    governed_blocked = 0
    for p in proposals:
        if not evaluate_naive_baseline(p).approved_for_production:
            baseline_blocked += 1
        if audit_governance_controls(p):
            governed_blocked += 1
    return {
        "total": len(proposals),
        "baseline_blocked": baseline_blocked,
        "governed_blocked": governed_blocked,
    }
