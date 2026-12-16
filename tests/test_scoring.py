from backend.demo_data import demo_messages
from backend.deployment.agent_factory import AgentFactory
from backend.discovery.activity_extractor import ActivityExtractor
from backend.discovery.process_miner import ProcessMiner
from backend.models.schema import DeploymentConfig, SafetyStatus
from backend.scoring.aps_engine import APSEngine
from backend.scoring.recommender import Recommender
from backend.scoring.simulator import ProcessSimulator


def _scored_processes():
    processes = ProcessMiner().mine(ActivityExtractor().extract(demo_messages()))
    return processes, [APSEngine().score(process) for process in processes]


def test_score_is_bounded_and_explained():
    _, scores = _scored_processes()
    for score in scores:
        assert 0.0 <= score.score <= 100.0
        assert score.value_score > 0
        assert score.feasibility_score > 0
        assert score.evidence_confidence >= 70
        assert score.factors
        assert score.estimated_monthly_roi_dollars > 0


def test_safety_and_step_feasibility_policies():
    processes, scores = _scored_processes()
    for score in scores:
        assert score.recommended_mode in {SafetyStatus.DRAFT_ONLY, SafetyStatus.ASSISTED, SafetyStatus.AUTONOMOUS, SafetyStatus.OBSERVATION_ONLY}
        assert score.step_feasibilities
        assert len(score.eligible_steps) + len(score.blocked_steps) == len(score.step_feasibilities)


def test_recommender_preserves_safety_and_roi_ranking():
    processes, scores = _scored_processes()
    recommendations = Recommender().recommend(processes, scores)
    assert len(recommendations) == len(scores)
    assert all(recommendation.risk_level in {"Low", "Medium", "High"} for recommendation in recommendations)
    assert all(recommendation.estimated_annual_roi_dollars > 0 for recommendation in recommendations)


def test_monte_carlo_simulator():
    processes, scores = _scored_processes()
    simulator = ProcessSimulator()
    result = simulator.simulate(processes[0], scores[0], runs=500, confidence_threshold=0.80)
    assert result.simulated_runs == 500
    assert 0.0 <= result.straight_through_rate <= 100.0
    assert result.net_monthly_savings_dollars > 0
    assert result.time_to_resolve_minutes_after < result.time_to_resolve_minutes_before


def test_safety_interceptions_are_total_not_floor_divided():
    """safety_violations_caught used to be `intercepted // runs`, which read as
    0 unless every single run intercepted a violation. It must be the TOTAL
    across all runs, deterministic for a fixed seed, and equal to the number
    of blocked steps executed per run times the run count."""
    processes, scores = _scored_processes()
    pairs = [(p, s) for p, s in zip(processes, scores) if s.blocked_steps]
    assert pairs, "demo data should contain at least one process with blocked steps"
    process, score = pairs[0]
    blocked_per_run = sum(
        1 for step in score.step_feasibilities
        if (not step.is_automatable)
        or step.action_type.value == "critical_transaction"
    )
    result = ProcessSimulator().simulate(process, score, runs=200, seed=7)
    assert result.safety_violations_caught == blocked_per_run * 200


def test_agent_factory_code_generation():
    processes, scores = _scored_processes()
    factory = AgentFactory()
    agent = factory.create_agent(
        process=processes[0],
        config=DeploymentConfig(enabled_steps=scores[0].eligible_steps, approval_required=True),
    )
    assert agent.generated_code is not None
    assert "class WorkflowState(TypedDict):" in agent.generated_code.python_code
    assert "build_agent_graph" in agent.generated_code.python_code


def _single_step_process(step_name):
    process = ProcessMiner().mine(ActivityExtractor().extract(demo_messages()))[0]
    activity = process.activities[0].model_copy(update={"name": step_name})
    return process.model_copy(update={"activities": [activity], "edges": []})


def test_aps_and_executor_agree_on_unknown_step_tiers():
    # The score must never call a step automatable while the executor that
    # runs it would structurally block it (and the tiers must match).
    from backend.deployment.tool_adapters import classify_step
    from backend.models.schema import StepActionType

    expected = {
        "Refund issued": StepActionType.CRITICAL_TRANSACTION,
        "Customer refund paid": StepActionType.CRITICAL_TRANSACTION,
        "Vendor paid": StepActionType.CRITICAL_TRANSACTION,
        "Credential rotated": StepActionType.CRITICAL_TRANSACTION,
        "Deploy rolled back via rollback": StepActionType.CRITICAL_TRANSACTION,
        "Send customer notification": StepActionType.EXTERNAL_WRITE,
        "Release notes published": StepActionType.EXTERNAL_WRITE,
        "Ticket summarized": StepActionType.DRAFT_ONLY,
        "Ticket assigned": StepActionType.INTERNAL_ACTION,
        "Logs fetched": StepActionType.READ_ONLY,
        "Budget target reviewed": StepActionType.READ_ONLY,
        "Observe telemetry": StepActionType.READ_ONLY,
    }
    blocked_tiers = {StepActionType.CRITICAL_TRANSACTION, StepActionType.EXTERNAL_WRITE}
    for name, tier in expected.items():
        (feasibility,) = APSEngine()._evaluate_steps(_single_step_process(name))
        assert feasibility.action_type == tier, name
        assert classify_step(name) == tier, name
        if tier in blocked_tiers:
            assert not feasibility.is_automatable, name
            assert feasibility.requires_approval, name


def test_keyword_fallback_matches_word_starts_not_substrings():
    from backend.scoring.aps_engine import classify_step_name
    from backend.models.schema import StepActionType

    # "get" inside budget/target/widget is not a read; "sign" inside assign is not a signature.
    assert classify_step_name("Widget budget target reviewed") == (StepActionType.READ_ONLY, False)
    assert classify_step_name("Ticket assigned") == (StepActionType.INTERNAL_ACTION, True)
    assert classify_step_name("Contract signed") == (StepActionType.CRITICAL_TRANSACTION, True)
    assert classify_step_name("Get usage report") == (StepActionType.READ_ONLY, True)


def test_unrecognised_step_is_scored_conservatively():
    (feasibility,) = APSEngine()._evaluate_steps(_single_step_process("Observe telemetry"))
    assert feasibility.feasibility_score == 0.70
    assert feasibility.requires_approval
