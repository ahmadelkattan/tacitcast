"""One-step rolling origins. The scorer sees outcomes only after review."""

from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np
import pandas as pd

from facts import FACT_TYPES, as_of
from forecast import CALIBRATION, Forecast, predict, scope
from history import history
from plan import plan, record_action
from scoring import Score, score


@dataclass(frozen=True)
class Week:
    prediction: Forecast
    score: Score | None
    dispatch: pd.DataFrame


def origins(tables, start=None, end=None, *, include_history=False):
    """Yield (prefix, common calibration pool, outcomes). Bounds are target Mondays."""
    first = date.fromisoformat(tables["calendar"].date.min())
    lo = date.fromisoformat(start) if start else first + timedelta(weeks=52)
    hi = (
        date.fromisoformat(end)
        if end
        else date.fromisoformat(tables["calendar"].date.max()) - timedelta(days=6)
    )
    if lo.weekday() or hi.weekday() or lo > hi or (lo - first).days < 7 * 52:
        raise ValueError("Supply ordered target Mondays with at least 52 weeks of history")
    archive = history(tables, (hi + timedelta(days=6)).isoformat(), next_week=False)
    initial = 52 * 7 if include_history else (lo - first).days
    residuals = []
    for n in range(initial - 7 * CALIBRATION, archive.n, 7):
        snapshot = archive.through(n)
        if n >= initial:
            yield snapshot, np.array(residuals[-CALIBRATION:]).ravel(), archive
        # The target week has now closed. Only later origins will see this error.
        base = predict(snapshot, residuals=np.empty(0)).depots
        actual = archive.by_depot(archive.orders[n : n + 7].sum(0))
        residuals.append((actual - base) / np.sqrt(np.maximum(base, 1)))


def settle(prediction, archive, reviewer=None):
    proposal = plan(prediction)
    review = (
        reviewer(proposal.to_dict("records"), prediction.snapshot.cutoff)
        if reviewer
        else {"accepted": True, "edits": []}
    )
    fallback = None
    if isinstance(review, dict) and review.get("ignored") is True:
        fallback, review = review.get("fallback"), None
    dispatch = record_action(proposal, review, fallback=fallback)
    scored = None if dispatch.cases.isna().any() else score(prediction, dispatch, archive)
    return Week(prediction, scored, dispatch)


def _issue(h, facts, pool, withdrawals, model=None):
    ledger = [withdrawals.get(f.id, f) for f in facts]
    result = predict(h, as_of(ledger, h.cutoff), model=model, residuals=pool)
    withdrawals.update((f.id, f) for f in result.withdrawn)
    return result


def replay(tables, facts=(), *, start=None, end=None, reviewer=None, model=None):
    """Yield Week objects. Default counterfactual policy accepts each proposal."""
    withdrawals = {}
    facts = tuple(facts)
    for h, pool, archive in origins(tables, start, end, include_history=bool(facts)):
        prediction = _issue(h, facts, pool, withdrawals, model)
        if start and str(h.days[h.n]) < start:
            continue
        yield settle(prediction, archive, reviewer)


def phase(fact, monday):
    """Include all intersecting weeks, then the next four complete weeks."""
    start = date.fromisoformat(monday)
    if start + timedelta(days=6) < date.fromisoformat(fact.start):
        return None
    if fact.end is None or start <= date.fromisoformat(fact.end):
        return "event"
    if (start - date.fromisoformat(fact.end)).days <= 28:
        return "after"
    return None


def _mask(frame, h, facts, level):
    result = np.zeros(len(frame), dtype=bool)
    for f in facts:
        stores, products = scope(h, f)
        selected = frame.sku.isin(h.skus[products])
        if level == "stores":
            selected &= frame.customer.isin(h.customers[stores])
        elif level == "depots":
            selected &= frame.depot.isin(h.regions[stores])
        result |= selected.to_numpy()
    return result


def summarize(week, selected):
    """Pool within the union of scopes. Charge depot costs once per item."""
    h, scorecard = week.prediction.snapshot, week.score
    stats = {}
    for level in ("stores", "depots", "supply"):
        rows = getattr(scorecard, level)
        cells = rows[_mask(rows, h, selected, level)]
        stats[f"{level}_mae"] = cells.absolute_error.mean()
        stats[f"{level}_bias"] = cells.error.mean()
        if level == "depots":
            stats["cost"] = cells.cost.sum()
    return stats


def replay_difference(
    tables, facts, *, fact_id=None, fact_type=None, start=None, end=None, event_windows=True
):
    """Paired ablation of one assertion and its revisions or a whole type, holding all other facts fixed.

    Positive savings mean lower cost with the selected information. Overlapping
    scopes are counted once. Both arms accept their own proposal.
    """
    if (fact_id is None) == (fact_type is None) or (fact_type and fact_type not in FACT_TYPES):
        raise ValueError("Select exactly one fact ID or type")
    facts = tuple(facts)
    selected = [
        f for f in facts if (f.id == fact_id if fact_id is not None else f.fact_type == fact_type)
    ]
    if not selected or (fact_id is not None and len(selected) != 1):
        raise ValueError("Unknown or ambiguous selection")
    if fact_id is not None:
        original = selected[0].revision_of or selected[0].id
        selected = [f for f in facts if (f.revision_of or f.id) == original]
    others = [f for f in facts if f not in selected]
    results = []
    withdrawn = {"with": {}, "without": {}}
    for h, pool, archive in origins(tables, start, end, include_history=True):
        # Even unscored origins may end-date a contradicted assertion.
        pair = {
            label: _issue(h, inputs, pool, withdrawn[label])
            for label, inputs in (("without", others), ("with", facts))
        }
        monday = str(h.days[h.n])
        if start and monday < start:
            continue
        scoped = [f for f in selected if not event_windows or phase(f, monday)]
        if not scoped:
            continue
        row = {
            "date": monday,
            "phase": "all"
            if not event_windows
            else ("event" if any(phase(f, monday) == "event" for f in scoped) else "after"),
        }
        for label, prediction in pair.items():
            week = settle(prediction, archive)
            row.update({f"{label}_{k}": v for k, v in summarize(week, scoped).items()})
        for metric in ("cost", "stores_mae", "depots_mae", "supply_mae"):
            row[f"saved_{metric}"] = row[f"without_{metric}"] - row[f"with_{metric}"]
        results.append(row)
    return pd.DataFrame(results)


def main():
    """Save an auditable operational replay with the accept-all policy."""
    from pathlib import Path

    from sources import load_tables

    folder = Path("build/replay")
    folder.mkdir(parents=True, exist_ok=True)
    weeks = list(replay(load_tables()))
    for level in ("stores", "depots", "supply"):
        results = pd.concat([getattr(week.score, level) for week in weeks], ignore_index=True)
        results.to_csv(folder / f"{level}.csv", index=False, float_format="%.8g")
    cost = sum(week.score.cost for week in weeks)
    print(f"{len(weeks)} accepted plans, total simulated cost {cost:,.2f}. Results in {folder}")


if __name__ == "__main__":
    main()
