"""One historical question per eligible store. The stock evaluator is separate."""

from dataclasses import replace
from datetime import timedelta

import numpy as np

from public import retail

from .dlinear import context, recover


def requests(history, mask, daily, *, random=False):
    """Prioritize expensive, plausibly false inferred stops. No access to stock records."""
    rng = np.random.default_rng(1731)
    pairs = history.train.pairs
    sales = history.train.sales
    if (
        mask.shape != history.hourly.shape
        or daily.shape != sales.shape
        or sales.shape[1] < 35
    ):
        raise ValueError("Mismatched or insufficient history")
    best = {}
    for t in range(sales.shape[1] - 7, sales.shape[1]):
        closed = mask[:, t]
        hours = history.hourly[:, t]
        possible = closed.any(axis=1) & (hours.sum(axis=1) > 0)
        quiet = (history.hourly[:, t - 28 : t] == 0).mean(axis=1)
        prob = np.where(closed, quiet, 1).prod(axis=1)
        value = np.maximum(daily[:, t] - sales[:, t], 0) * prob
        for row in np.flatnonzero(possible):
            store, product = pairs[row]
            worth = rng.random() if random else float(value[row])
            if store not in best or worth > best[store][0]:
                best[store] = (worth, product, t)
    for store, (_, product, t) in sorted(best.items()):
        day = (history.issue + timedelta(days=t + 1 - sales.shape[1])).isoformat()
        yield store, {"kind": "stockout", "product": product, "on": day}


def overlay(history, base, replies):
    """Only logged pair-days can change the inferred mask."""
    row = {key: i for i, key in enumerate(history.train.pairs)}
    seen = set()
    out = base.copy()
    for reply in replies:
        if reply is None:
            continue
        split, store, product, when, field = reply["source"]
        hours = reply["hours"]
        if (
            split != "train"
            or field != "hours_stock_status"
            or store in seen
            or any(
                type(h) is not int or h < retail.OPEN or h >= retail.CLOSE_HOUR
                for h in hours
            )
        ):
            raise ValueError("Expected one valid historical answer per store")
        t = retail._day_index(when, history.issue, base.shape[1])
        out[row[store, product], t] = np.isin(
            np.arange(retail.OPEN, retail.CLOSE_HOUR), hours
        )
        seen.add(store)
    return out


def ask(history, keeper, mask, daily, *, random=False):
    def policy(h, answer):
        for who, q in requests(h, mask, daily, random=random):
            answer(who, q, [], h.issue.isoformat())

    budget = len({s for s, _ in history.train.pairs})
    # stock_acquire also returns a legacy mean-fill prediction. Consume only its
    # audited replies and substitute DLinear for every recovery arm.
    _, replies = retail.stock_acquire(history, keeper, policy, budget)
    out = overlay(history, mask, replies)
    changed = (out != mask).any(axis=2)
    return out, {
        "taps": len(replies),
        "unsure": sum(r is None for r in replies),
        "corrected_days": int(changed.sum()),
        "removed_hours": int((mask & ~out).sum()),
        "added_hours": int((out & ~mask).sum()),
    }


def forecast(h, daily):
    panel = replace(h.train, sales=daily)
    return retail.predict(panel, h.calendar, issue=h.issue)["past_activity"]


def issue(h, keeper, params):
    cov = context(h)
    mask = retail.infer_stockouts(h.hourly)
    daily = recover(h, mask, cov, params)
    outputs = {"raw": forecast(h, h.train.sales), "inferred": forecast(h, daily)}
    audit = {}
    for name in ("targeted", "random"):
        edited, audit[name] = ask(h, keeper, mask, daily, random=name == "random")
        outputs[name] = forecast(h, recover(h, edited, cov, params))
    # This final comparator alone receives unrestricted historical flags.
    outputs["annotated"] = forecast(h, recover(h, keeper.out, cov, params))
    return outputs, audit
