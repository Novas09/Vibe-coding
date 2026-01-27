from process_autopsy_analyzer.calculations import apply_automation_impact, compute_step_metrics
from process_autopsy_analyzer.models import Config, Step


def test_compute_metrics_basic():
    steps = [
        Step(
            name="A",
            role="Role",
            time_min=30,
            freq_per_week=2,
            manual=True,
            wait_min=10,
            error_rate=10,
        )
    ]
    config = Config(weeks_per_year=48, role_hourly_rates={}, default_hourly_rate=600)
    metrics = compute_step_metrics(steps, config)
    assert len(metrics) == 1
    metric = metrics[0]
    assert metric["touch_week_min"] == 60
    assert metric["wait_week_min"] == 20
    assert metric["rework_week_min"] == 6
    assert metric["hourly_rate"] == 600
    assert round(metric["cost_week"], 2) == 660.0
    assert metric["cost_year"] == metric["cost_week"] * 48


def test_compute_metrics_role_rate_fallback():
    steps = [
        Step(
            name="A",
            role="Missing",
            time_min=10,
            freq_per_week=1,
            manual=False,
            wait_min=0,
            error_rate=0,
        )
    ]
    config = Config(weeks_per_year=48, role_hourly_rates={}, default_hourly_rate=500)
    metrics = compute_step_metrics(steps, config)
    assert metrics[0]["hourly_rate"] == 500


def test_score_caps_at_100():
    steps = [
        Step(
            name="A",
            role="Role",
            time_min=100,
            freq_per_week=10,
            manual=True,
            wait_min=100,
            error_rate=100,
        )
    ]
    config = Config()
    metrics = compute_step_metrics(steps, config)
    assert metrics[0]["score"] == 100


def test_automation_impact_adjusts_values():
    steps = [
        Step(
            name="A",
            role="Role",
            time_min=100,
            freq_per_week=1,
            manual=True,
            wait_min=0,
            error_rate=20,
        )
    ]
    adjusted = apply_automation_impact(steps, time_reduction=0.5, error_reduction=0.25)
    assert adjusted[0].time_min == 50
    assert adjusted[0].error_rate == 15


def test_zero_frequency_costs():
    steps = [
        Step(
            name="A",
            role="Role",
            time_min=100,
            freq_per_week=0,
            manual=False,
            wait_min=10,
            error_rate=10,
        )
    ]
    metrics = compute_step_metrics(steps, Config())
    assert metrics[0]["cost_week"] == 0
