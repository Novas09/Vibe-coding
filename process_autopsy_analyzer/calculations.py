from __future__ import annotations

from dataclasses import asdict
from typing import Dict, List

from .models import Config, Step


def _hourly_rate(role: str, config: Config) -> float:
    return config.role_hourly_rates.get(role, config.default_hourly_rate)


def compute_step_metrics(steps: List[Step], config: Config) -> List[Dict[str, float]]:
    max_touch_week = max(
        (step.time_min * step.freq_per_week for step in steps), default=0
    )
    max_freq = max((step.freq_per_week for step in steps), default=0)
    max_wait = max((step.wait_min * step.freq_per_week for step in steps), default=0)

    metrics: List[Dict[str, float]] = []
    for step in steps:
        touch_week_min = step.time_min * step.freq_per_week
        wait_week_min = step.wait_min * step.freq_per_week
        rework_week_min = step.time_min * (step.error_rate / 100) * step.freq_per_week
        hourly_rate = _hourly_rate(step.role, config)
        cost_week = ((touch_week_min + rework_week_min) / 60) * hourly_rate
        cost_month = cost_week * 4.33
        cost_year = cost_week * config.weeks_per_year

        score = 0.0
        if step.manual:
            score += 30
        if max_touch_week > 0:
            score += (touch_week_min / max_touch_week) * 30
        if max_freq > 0:
            score += (step.freq_per_week / max_freq) * 20
        score += (step.error_rate / 100) * 10
        if max_wait > 0:
            score += (wait_week_min / max_wait) * 10
        score = round(min(max(score, 0), 100))

        metrics.append(
            {
                **asdict(step),
                "touch_week_min": touch_week_min,
                "wait_week_min": wait_week_min,
                "rework_week_min": rework_week_min,
                "hourly_rate": hourly_rate,
                "cost_week": cost_week,
                "cost_month": cost_month,
                "cost_year": cost_year,
                "score": score,
            }
        )
    return metrics


def apply_automation_impact(steps: List[Step], time_reduction: float, error_reduction: float) -> List[Step]:
    adjusted: List[Step] = []
    for step in steps:
        adjusted.append(
            Step(
                id=step.id,
                name=step.name,
                role=step.role,
                time_min=step.time_min * (1 - time_reduction),
                freq_per_week=step.freq_per_week,
                manual=step.manual,
                wait_min=step.wait_min,
                error_rate=step.error_rate * (1 - error_reduction),
            )
        )
    return adjusted
