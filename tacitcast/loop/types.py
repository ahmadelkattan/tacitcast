"""Value types shared by acquisition policies and application adapters."""

import itertools
import math
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class Series:
    entity: str
    variable: str
    description: str
    frequency: str
    past: tuple[str, ...]
    history: tuple[float, ...]
    future: tuple[str, ...]

    def __post_init__(self):
        if (
            not self.future
            or len(self.past) != len(self.history)
            or not any(map(math.isfinite, self.history))
        ):
            raise ValueError("Need dated history and a forecast clock")
        times = tuple(map(datetime.fromisoformat, self.past + self.future))
        if any(a >= b for a, b in itertools.pairwise(times)):
            raise ValueError("Clock must increase past the cutoff")

    @property
    def period(self):
        return {
            "1 hour": 24,
            "1 day": 7,
            "1 minute": 60,
            "5 minutes": 12,
            "1 second": 60,
            "7 days": 52,
            "28 days": 12,
            "31 days": 12,
            "90 days": 4,
            "6 hours": 4,
            "13 minutes": 111,
        }.get(self.frequency, 1)

    def brief(self):
        return {
            "entity": self.entity,
            "variable": self.variable,
            "description": self.description,
            "past": [self.past[0], self.past[-1]],
            "frequency": self.frequency,
            "future": [self.future[0], self.future[-1]],
        }


@dataclass(frozen=True, slots=True)
class Source:
    id: str
    text: str


@dataclass(frozen=True, slots=True)
class Need:
    series: str
    entity: str
    variable: str
    start: str
    end: str
    kind: str
    question: str
    value: float
    terms: str
    parent: str = ""

    def query(self):
        return f"{self.entity} {self.variable} {self.start} to {self.end} {self.terms} {self.question}"
