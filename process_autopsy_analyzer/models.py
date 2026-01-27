from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict
from uuid import uuid4


@dataclass
class Step:
    name: str
    role: str
    time_min: float
    freq_per_week: float
    manual: bool
    wait_min: float
    error_rate: float
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass
class Config:
    weeks_per_year: int = 48
    role_hourly_rates: Dict[str, float] = field(default_factory=dict)
    default_hourly_rate: float = 500.0
