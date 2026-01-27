from __future__ import annotations

from typing import List, Tuple

from .models import Step

EXPECTED_FIELDS = 7


def _parse_bool(value: str) -> bool:
    if value == "1":
        return True
    if value == "0":
        return False
    raise ValueError("manual must be 0 or 1")


def parse_dsl(text: str) -> Tuple[List[Step], List[str]]:
    steps: List[Step] = []
    errors: List[str] = []
    for idx, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        parts = [part.strip() for part in line.split("|")]
        if len(parts) != EXPECTED_FIELDS:
            errors.append(
                f"Line {idx}: expected {EXPECTED_FIELDS} fields, got {len(parts)}."
            )
            continue
        name, role, time_min, freq_per_week, manual, wait_min, error_rate = parts
        try:
            time_min_val = float(time_min)
            freq_val = float(freq_per_week)
            wait_val = float(wait_min)
            error_val = float(error_rate)
            manual_val = _parse_bool(manual)
        except ValueError as exc:
            errors.append(f"Line {idx}: {exc}.")
            continue
        if time_min_val < 0 or freq_val < 0 or wait_val < 0:
            errors.append(f"Line {idx}: numeric values must be >= 0.")
            continue
        if not 0 <= error_val <= 100:
            errors.append(f"Line {idx}: error_rate must be between 0 and 100.")
            continue
        if not name:
            errors.append(f"Line {idx}: name is required.")
            continue
        if not role:
            errors.append(f"Line {idx}: role is required.")
            continue
        steps.append(
            Step(
                name=name,
                role=role,
                time_min=time_min_val,
                freq_per_week=freq_val,
                manual=manual_val,
                wait_min=wait_val,
                error_rate=error_val,
            )
        )
    return steps, errors
