"""Small, immutable assertions. Optional quoted changes retain their evidence."""

import math
import re
from dataclasses import dataclass, replace
from datetime import date
from numbers import Real
from typing import Literal, get_args

FactType = Literal[
    "temporary_drop",
    "blocked_demand",
    "borrowed_demand",
    "closure",
    "promotion",
    "capacity_change",
    "planned_decision",
    "lasting_change",
    "none",
]
FACT_TYPES = get_args(FactType)
PLANT = {"capacity_change", "planned_decision"}


@dataclass(frozen=True)
class StatedChange:
    """A literal magnitude, never a forecast. The caller must attest the quote's origin."""

    value: float
    unit: Literal["percent", "factor", "absolute"]
    direction: Literal["up", "down"]
    quote: str

    def __post_init__(self):
        if (
            isinstance(self.value, bool)
            or not isinstance(self.value, Real)
            or not math.isfinite(self.value)
            or self.value < 0
            or self.unit not in ("percent", "factor", "absolute")
            or self.direction not in ("up", "down")
            or not isinstance(self.quote, str)
        ):
            raise ValueError("Invalid change, unit, direction or quote")
        text = self.quote.casefold()
        if self.unit == "factor":
            if self.value <= 0:
                raise ValueError("A factor must be positive")
            words = {2: r"\bdoubl(?:e[sd]?|ing)\b", 3: r"\btripl(?:e[sd]?|ing)\b"}
            if self.value in words and re.search(words[self.value], text):
                if self.direction != "up":
                    raise ValueError("Inconsistent factor direction")
                return
            if re.search(r"\b(?:half|halv(?:e[sd]?|ing))\b", text) and self.value in (0.5, 2):
                if self.direction != "down":
                    raise ValueError("Inconsistent factor direction")
                return
            if self.value < 1 and self.direction == "up":
                raise ValueError("Inconsistent factor direction")
        number = r"(?<![\w.,])([0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?)(?![0-9]|[.,][0-9])"
        if self.unit == "absolute":
            text = re.sub(r"\b\d{1,4}[-/]\d{1,2}[-/]\d{1,4}\b", "", text)
        suffix = {
            "percent": r"\s*(?:%|percent\b|per cent\b)",
            "absolute": r"(?!\w|\s*(?:%|percent\b|per cent\b|times\b|×|x\b|-?fold\b))",
            "factor": r"\s*(?:x\b|×|times\b|[- ]?fold\b)",
        }[self.unit]
        for match in re.finditer(number + suffix, text):
            if float(match[1].replace(",", "")) == self.value:
                return
        raise ValueError("Stated magnitude with matching units must occur in the quote")


@dataclass(frozen=True)
class Fact:
    id: str
    fact_type: FactType
    stage: str
    start: str
    end: str | None  # inclusive stated or expected end
    learned: str
    source: str
    kind: Literal["answered", "conversation", "inference", "hypothetical", "rejected"]
    confidence: float
    depot: str | None = None
    customers: tuple[str, ...] = ()
    products: tuple[str, ...] = ()
    storage: str | None = None
    direction: Literal["up", "down"] | None = None
    weekdays: tuple[int, ...] = ()  # Monday = 0, empty means every day
    status: Literal["active", "end-dated"] = "active"
    ended_on: str | None = None  # first day the assertion was withdrawn

    stated_change: StatedChange | None = None
    revision_of: str | None = None  # original assertion ID, for grouped replay
    all_customers: bool = False  # explicit opt-in for company-wide retail assertions

    def __post_init__(self):
        if not isinstance(self.source, str) or not self.source.strip():
            raise ValueError("A source must identify the speaker")
        if type(self.all_customers) is not bool or (
            self.all_customers
            and (self.stage != "retail" or self.customers or self.depot is not None)
        ):
            raise ValueError("A global retail scope cannot also select stores")
        if self.stated_change is not None and not isinstance(self.stated_change, StatedChange):
            raise ValueError("A change needs its original quote")
        if self.stated_change and self.direction and self.stated_change.direction != self.direction:
            raise ValueError("Conflicting change directions")
        if self.revision_of is not None and (not self.revision_of or self.revision_of == self.id):
            raise ValueError("A revision needs a distinct original ID")
        if not self.start or not self.learned:
            raise ValueError("Both start and learned days are required")
        if self.fact_type not in FACT_TYPES or not self.id or not self.source:
            raise ValueError("A fact needs an ID, a supported type and a source")
        if (
            self.kind not in ("answered", "conversation", "inference", "hypothetical", "rejected")
            or not 0 <= self.confidence <= 1
        ):
            raise ValueError("Invalid provenance or confidence")
        if self.status not in ("active", "end-dated") or (self.status == "active") != (
            self.ended_on is None
        ):
            raise ValueError("Withdrawal requires status end-dated and a knowledge date")
        for day in (self.start, self.learned, self.end, self.ended_on):
            if day is not None and date.fromisoformat(day).isoformat() != day:
                raise ValueError("Use ISO calendar dates")
        if self.end is None and self.fact_type not in ("lasting_change", "none"):
            raise ValueError("A temporary event needs its stated or expected end")
        if (self.end and self.end < self.start) or (self.ended_on and self.ended_on < self.learned):
            raise ValueError("Dates out of order")
        for key in ("customers", "products", "weekdays"):
            values = getattr(self, key)
            if isinstance(values, str) or len(set(values)) != len(values):
                raise ValueError(f"{key} must be a sequence of distinct values")
            object.__setattr__(self, key, tuple(values))
        if not set(self.weekdays) <= set(range(7)) or self.direction not in (None, "up", "down"):
            raise ValueError("Invalid weekdays or direction")
        if self.weekdays and self.fact_type == "blocked_demand":
            raise ValueError("A block must specify a continuous interval")
        if self.fact_type != "none":
            expected = "plant" if self.fact_type in PLANT else "retail"
            if self.stage != expected or (expected == "plant" and (self.depot or self.customers)):
                raise ValueError("Scope does not match the type")
            if expected == "plant" and self.direction is None:
                raise ValueError("State whether capacity goes up or down")

    def usable(self, cutoff: str) -> bool:
        return (
            self.learned <= cutoff
            and (self.ended_on is None or cutoff < self.ended_on)
            and self.kind in ("answered", "conversation")
            and self.source.strip().casefold() not in ("assistant", "ai", "model")
            and self.fact_type != "none"
            and self.confidence > 0
        )

    def withdraw(self, on: str):
        """Keep the original assertion usable in replays before the correction."""
        return replace(self, status="end-dated", ended_on=on)


def as_of(ledger, cutoff):
    """Only available assertions. A scheduled future withdrawal is still private."""
    return tuple(
        replace(f, ended_on=None, status="active") if f.ended_on else f
        for f in ledger
        if f.usable(cutoff)
    )


def company_effect(fact, observed=None, *, holiday_lift=None):
    """Map a scoped, as-of assertion to the operation on its company multiplier.

    Source points to the immutable assertion ID. Size comes from the company's
    own order/calendar or production calculation, never a speaker's estimate.
    A missing factor defers sizing to the plant policy or abstains on demand.
    """
    from effects import Effect, Window

    if fact.fact_type == "none":
        return None
    kind = {
        "temporary_drop": "excursion",
        "blocked_demand": "excursion",
        "borrowed_demand": "excursion",
        "closure": "stop",
        "promotion": "excursion",
        "capacity_change": "excursion",
        "planned_decision": "seasonal_change",
        "lasting_change": "mean_shift",
    }[fact.fact_type]
    provenance = {
        "source": fact.id,
        "quote": fact.fact_type,
        "window": Window(start=fact.start, end=fact.end, weekdays=fact.weekdays),
        "tier": "computed",
        "direction": fact.direction,
    }
    if kind == "stop":
        return Effect(kind, **provenance)
    if fact.fact_type == "blocked_demand" and observed is not None:
        return Effect("bounds", upper=float(observed), **provenance)
    if fact.fact_type == "promotion" and observed is None and holiday_lift is not None:
        observed = max(1, holiday_lift)
    value = None if observed is None else float(observed)
    return Effect(kind, unit="factor", value=value, **provenance)
