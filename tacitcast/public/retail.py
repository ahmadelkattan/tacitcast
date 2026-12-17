"""FreshRetailNet-50K. See docs/public-data.md for stockouts and retail.md for activity."""

import argparse
import hashlib
import json
from dataclasses import dataclass, replace
from datetime import date, timedelta
from functools import cached_property
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

import numpy as np
import pandas as pd

ROOT = Path("build/retail")
REVISION = "c374e85975c82816c495acfa904cc55ab14a47d3"
BASE = f"https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K/resolve/{REVISION}/data"
SHA256 = {
    "train": "6706832db892bbae4969c19d87e07975d2543d2ba7d7d4756360654785de5a3d",
    "eval": "1b118840664280c6b88bffc84c80ee1f54c05d911e354b7599e5da10995e960e",
}
CLOSE = date(2024, 6, 25)
ARMS = ("calendar", "past_activity", "perfect_activity")


def verify(path, split):
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if digest != SHA256[split]:
        raise ValueError(f"{path} failed SHA-256 verification")


def download(root=ROOT):
    """Fetch only missing Parquet files. Reject unexpected bytes before use."""
    root.mkdir(exist_ok=True, parents=True)
    for split in SHA256:
        dest = root / f"{split}.parquet"
        if dest.exists():
            verify(dest, split)
            continue
        with NamedTemporaryFile(dir=root, delete=False) as out:
            temp = Path(out.name)
            try:
                with urlopen(f"{BASE}/{split}.parquet", timeout=180) as source:
                    while chunk := source.read(1024 * 1024):
                        out.write(chunk)
                out.close()
                verify(temp, split)
                temp.replace(dest)
            finally:
                temp.unlink(missing_ok=True)


@dataclass(frozen=True)
class Panel:
    pairs: tuple[tuple[int, int], ...]
    sales: np.ndarray
    holiday: np.ndarray
    activity: np.ndarray


def read_panel(split, root=ROOT):
    return _panel_rows(split, root)[0]


def _panel_rows(split, root):
    """Keep Parquet row positions for alignment of the separate hourly columns."""
    path = root / f"{split}.parquet"
    verify(path, split)
    start, n = (-89, 90) if split == "train" else (1, 7)
    keys = ["store_id", "product_id", "dt"]
    fields = ["sale_amount", "holiday_flag", "activity_flag"]
    df = pd.read_parquet(path, columns=keys + fields, engine="pyarrow").sort_values(keys)
    calendar = pd.date_range(CLOSE + timedelta(days=start), periods=n).strftime("%Y-%m-%d")
    if len(df) != 50_000 * n or df.isna().any().any():
        raise ValueError("Missing or unexpected series or fields")
    if not (df.dt.to_numpy().reshape(-1, n) == np.array(calendar)).all():
        raise ValueError("Unaligned dates")
    pair_keys = df[keys[:2]].to_numpy().reshape(-1, n, 2)
    pairs = tuple(map(tuple, pair_keys[:, 0].tolist()))
    if len(set(pairs)) != 50_000 or not (pair_keys == pair_keys[:, :1]).all():
        raise ValueError("Duplicate or incomplete pair")
    sales, holiday, activity = (df[c].to_numpy().reshape(-1, n) for c in fields)
    if not np.isfinite(sales).all() or (sales < 0).any():
        raise ValueError("Unexpected sales")
    if not np.isin(holiday, [0, 1]).all() or not np.isin(activity, [0, 1]).all():
        raise ValueError("Unexpected flag")
    return Panel(pairs, sales, holiday, activity), df.index.to_numpy()


@dataclass(frozen=True)
class Retailer:
    """One simulated schedule keeper per store with access to seven dated bits per SKU."""

    pairs: tuple[tuple[int, int], ...]
    flags: np.ndarray
    issue: date = CLOSE

    def __post_init__(self):
        if self.flags.shape != (len(self.pairs), 7) or not np.isin(self.flags, [0, 1]).all():
            raise ValueError("Expected seven binary activity flags per store-product")

    def week(self, at):
        """Batch equivalent of asking 'Is there activity?' for each pair and date."""
        if at != self.issue.isoformat():
            raise ValueError("Schedule available only at the fixed issue")
        return self.flags.copy()

    def answer(self, person, question, options, at):
        """One-tap interface. Use the store as person, product and ISO on as keys."""
        if (
            at != self.issue.isoformat()
            or question.get("kind") != "context"
            or set(question) != {"kind", "product", "on"}
            or type(person) is not int
            or type(question["product"]) is not int
        ):
            return None
        try:
            row = self.pairs.index((person, question["product"]))
            day = (date.fromisoformat(question["on"]) - self.issue).days
        except (ValueError, KeyError, TypeError):
            return None
        if not 1 <= day <= 7 or question["on"] != (self.issue + timedelta(days=day)).isoformat():
            return None
        active = bool(self.flags[row, day - 1])
        choice = {
            "label": "Active" if active else "Inactive",
            "fact_type": "promotion" if active else "none",
        }
        if choice not in options:
            return None
        return {
            "option": choice,
            "via": "schedule",
            "source": (
                "eval" if self.issue == CLOSE else "train",
                person,
                question["product"],
                question["on"],
                "activity_flag",
            ),
        }


def _features(sales, holiday, day, past_activity=None, future_activity=None):
    """Rows are store-products. Day 0 always means the Wednesday after a Tuesday issue."""
    level = sales[:, -28:].mean(axis=1)
    cols = [
        np.ones(len(level)),
        level,
        sales[:, -7:].mean(axis=1),
        sales[:, -1],
        sales[:, day - 7],
        sales[:, day - 28 :: 7].mean(axis=1),
        holiday[:, day] * level,
        *(level * (day == d) for d in range(1, 7)),
    ]
    if past_activity is not None:
        cols.extend(
            [
                level * past_activity[:, day - 7],
                level * past_activity[:, -7:].mean(axis=1),
                level * past_activity[:, -28:].mean(axis=1),
            ]
        )
    if future_activity is not None:
        cols.append(level * future_activity[:, day])
    return np.column_stack(cols)


def predict(train, holiday, schedule=None, *, issue=CLOSE):
    """Fit nested pooled regressions on train only, sharing cross-products across arms."""
    if train.sales.shape[1] < 35 or holiday.shape != (len(train.pairs), 7):
        raise ValueError("Need four weeks of lags, a completed training week and a calendar")
    if schedule is not None and schedule.pairs != train.pairs:
        raise ValueError("Schedule for different series")
    future = None if schedule is None else schedule.week(issue.isoformat())
    gram = None
    # Backwards from the issue: train on completed, non-overlapping Wed–Tue weeks.
    for stop in range(train.sales.shape[1] - 7, 27, -7):
        week = slice(stop, stop + 7)
        for day in range(7):
            x = _features(
                train.sales[:, :stop],
                train.holiday[:, week],
                day,
                train.activity[:, :stop],
                train.activity[:, week],
            )
            xy = np.column_stack((x, train.sales[:, stop + day]))
            if gram is None:
                gram = np.zeros((xy.shape[1], xy.shape[1]))
            gram += xy.T @ xy
    forecasts = {"seasonal_naive": train.sales[:, -7:].copy()}
    # Extra columns follow the shared calendar design in a fixed order.
    for arm in ARMS:
        if arm == "perfect_activity" and future is None:
            continue
        past = None if arm == "calendar" else train.activity
        flags = future if arm == "perfect_activity" else None
        days = [_features(train.sales, holiday, d, past, flags) for d in range(7)]
        p = days[0].shape[1]
        beta = np.linalg.lstsq(gram[:p, :p], gram[:p, -1], rcond=None)[0]
        forecasts[arm] = np.maximum(0, np.column_stack([x @ beta for x in days]))
    return forecasts


def metrics(history, observed, predicted):
    scale = np.abs(history[:, 7:] - history[:, :-7]).mean(axis=1)
    positive = scale > 0
    err = predicted - observed
    ratios = np.abs(err[positive]).mean(axis=1) / scale[positive]
    return {
        "weekly_wape": float(np.abs(err.sum(axis=1)).sum() / observed.sum()),
        "daily_wape": float(np.abs(err).sum() / observed.sum()),
        "daily_mase": float(ratios.mean()),
        "median_daily_mase": float(np.median(ratios)),
        "scaled_pairs": int(positive.sum()),
    }


def stylized(history):
    weeks = history[:, -84:].reshape(-1, 12, 7).sum(axis=2)
    a, b = weeks[:, :-1], weeks[:, 1:]
    a, b = a - a.mean(axis=1, keepdims=True), b - b.mean(axis=1, keepdims=True)
    scale = np.sqrt((a**2).sum(axis=1) * (b**2).sum(axis=1))
    corr = (a * b).sum(axis=1)[scale > 0] / scale[scale > 0]
    return {
        "weekly_p10_25_50_75_90_99": np.quantile(weeks, [0.1, 0.25, 0.5, 0.75, 0.9, 0.99]).tolist(),
        "zero_weeks": int((weeks == 0).sum()),
        "zero_share": float((weeks == 0).mean()),
        "lag1_pairs": len(corr),
        "lag1_p10_50_90": np.quantile(corr, [0.1, 0.5, 0.9]).tolist(),
        "lag1_mean": float(corr.mean()),
    }


def rolling(train):
    """Post hoc robustness check. Exclude every published evaluation-day measurement."""
    out = {}
    for length in (62, 69, 76, 83):
        issue = CLOSE - timedelta(days=90 - length)
        prefix = Panel(
            train.pairs,
            train.sales[:, :length],
            train.holiday[:, :length],
            train.activity[:, :length],
        )
        week = slice(length, length + 7)
        schedule = Retailer(train.pairs, train.activity[:, week], issue)
        forecasts = predict(prefix, train.holiday[:, week], schedule, issue=issue)
        wape = {
            key: metrics(prefix.sales, train.sales[:, week], forecast)["weekly_wape"]
            for key, forecast in forecasts.items()
        }
        out[issue.isoformat()] = {
            "wape": wape,
            "gain_over_past": 1 - wape["perfect_activity"] / wape["past_activity"],
        }
    return out


def evaluate(root=ROOT):
    train, target = (read_panel(split, root) for split in ("train", "eval"))
    if train.pairs != target.pairs:
        raise ValueError("Different training and evaluation pairs")
    retailer = Retailer(target.pairs, target.activity)
    forecasts = predict(train, target.holiday, retailer)
    scores = {k: metrics(train.sales, target.sales, v) for k, v in forecasts.items()}
    oracle = scores["perfect_activity"]["weekly_wape"]
    # Aggregate loss by store without offsetting errors of different products.
    stores = [s for s, _ in train.pairs]
    by_store = {
        arm: np.bincount(stores, weights=np.abs((pred - target.sales).sum(axis=1)))
        for arm, pred in forecasts.items()
    }
    return {
        "revision": REVISION,
        "stores": len(set(stores)),
        "products": len({p for _, p in train.pairs}),
        "stores_improved_by_oracle": {
            arm: int((by_store["perfect_activity"] < by_store[arm]).sum())
            for arm in ("calendar", "past_activity")
        },
        "pairs": len(train.pairs),
        "calendar_and_history_questions": 0,
        "oracle_daily_answers": int(target.activity.size),
        "active_answers": int(target.activity.sum()),
        "model_cost_usd": 0,
        "training": stylized(train.sales),
        "scores": scores,
        "relative_oracle_gain": {
            arm: 1 - oracle / scores[arm]["weekly_wape"] for arm in ("calendar", "past_activity")
        },
    }


# Follow Wang et al. (https://arxiv.org/html/2505.16319v6, §§4–5) in recovering
# hourly history before daily forecasting and grading uncensored days separately.
# The card's hours_stock_status=1 means OUT, opposite the paper's availability s.
OPEN, CLOSE_HOUR = 6, 22
WIDTH = CLOSE_HOUR - OPEN


def _hourly_panel(split, root):
    """Stream Arrow lists and check alignment, status polarity and daily totals."""
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    panel, order = _panel_rows(split, root)
    # Invert the sort so row i of the file lands on the correct pair and day.
    rows = np.argsort(order)
    sales = np.empty((len(rows), WIDTH))
    out = np.empty(sales.shape, dtype=bool)
    path = root / f"{split}.parquet"
    columns = ["hours_sale", "hours_stock_status", "stock_hour6_22_cnt"]
    start = 0
    for batch in pq.ParquetFile(path).iter_batches(columns=columns):
        pos = rows[start : start + len(batch)]
        start += len(batch)
        values = []
        for field in columns[:2]:
            col = batch.column(field)
            if col.null_count or not (pc.list_value_length(col).to_numpy() == 24).all():
                raise ValueError(f"Expected 24 values of {field}")
            values.append(col.flatten().to_numpy(zero_copy_only=False).reshape(-1, 24))
        hourly, status = values
        if not np.isfinite(hourly).all() or (hourly < 0).any() or not np.isin(status, [0, 1]).all():
            raise ValueError("Invalid hourly data")
        sales[pos] = hourly[:, OPEN:CLOSE_HOUR]
        out[pos] = status[:, OPEN:CLOSE_HOUR]
        if not np.allclose(hourly.sum(axis=1), panel.sales.ravel()[pos]) or not np.array_equal(
            out[pos].sum(axis=1), batch.column(columns[2]).to_numpy()
        ):
            raise ValueError("Hourly data disagree with daily totals")
    shape = (*panel.sales.shape, WIDTH)
    return panel, sales.reshape(shape), out.reshape(shape)


@dataclass(frozen=True)
class StockHistory:
    """Policy inputs. Hour index 0 is 06:00, day -1 is the Tuesday issue."""

    train: Panel
    hourly: np.ndarray
    calendar: np.ndarray
    issue: date = CLOSE

    def __post_init__(self):
        if (
            self.hourly.shape != (*self.train.sales.shape, WIDTH)
            or self.calendar.shape != (len(self.train.pairs), 7)
            or self.issue.weekday() != 1
            or self.train.sales.shape[0] != len(self.train.pairs)
        ):
            raise ValueError("Expected aligned history, Tuesday issue and a seven-day calendar")


def _day_index(iso, issue, days):
    day = date.fromisoformat(iso)
    k = (day - issue).days + days - 1
    if day.isoformat() != iso or not 0 <= k < days:
        raise ValueError("Outside history")
    return k


@dataclass(frozen=True)
class StockKeeper:
    """Evaluator only. One tap returns the marked hours for one past pair-day."""

    pairs: tuple[tuple[int, int], ...]
    out: np.ndarray
    issue: date = CLOSE

    def __post_init__(self):
        if (
            self.out.ndim != 3
            or self.out.shape[::2] != (len(self.pairs), WIDTH)
            or self.out.dtype != bool
            or len(self.index) != len(self.pairs)
        ):
            raise ValueError("Expected one boolean operational-hour panel per unique pair")

    @cached_property
    def index(self):
        return {key: i for i, key in enumerate(self.pairs)}

    def answer(self, person, question, options, at):
        if (
            at != self.issue.isoformat()
            or options not in ([], ())
            or not isinstance(question, dict)
            or set(question) != {"kind", "product", "on"}
            or question["kind"] != "stockout"
            or type(person) is not int
            or type(question["product"]) is not int
        ):
            return None
        product, on = question["product"], question["on"]
        try:
            row = self.index[person, product]
            day = _day_index(on, self.issue, self.out.shape[1])
        except (KeyError, TypeError, ValueError):
            return None
        return {
            "source": ("train", person, product, on, "hours_stock_status"),
            "hours": tuple((np.flatnonzero(self.out[row, day]) + OPEN).tolist()),
        }


def stock_history(root=ROOT):
    """Load training only. 26 Jun–2 Jul has one weekend and no extra holidays."""
    train, hours, out = _hourly_panel("train", root)
    calendar = np.tile([0, 0, 0, 1, 1, 0, 0], (len(train.pairs), 1))
    return StockHistory(train, hours, calendar), StockKeeper(train.pairs, out)


def infer_stockouts(hourly):
    """Flag unlikely runs through close. Product of no-sale rates assumes independence."""
    mask = np.zeros(hourly.shape, dtype=bool)
    zeros = np.zeros(hourly.shape[::2], dtype=int)
    for t in range(hourly.shape[1]):
        quiet = hourly[:, t] == 0
        if t >= 7:
            # One trailing run per pair-day, possibly the entire business day.
            suffix = np.logical_and.accumulate(quiet[:, ::-1], axis=1)[:, ::-1]
            prob = np.where(suffix, zeros / min(t, 28), 1.0).prod(axis=1)
            mask[:, t] = suffix & (prob <= 0.1)[:, None]
        zeros += quiet
        if t >= 28:
            zeros -= hourly[:, t - 28] == 0
    return mask


def rebuild(history, mask):
    """Causal pair-hour mean over preceding 28 days, excluding masked observations."""
    hours = history.hourly
    if mask.shape != hours.shape or mask.dtype != bool:
        raise ValueError("Mask must align with the observed operational hours")
    daily = history.train.sales.astype(float, copy=True)
    total = np.zeros(hours.shape[::2])
    count = np.zeros(total.shape, dtype=int)
    for t in range(hours.shape[1]):
        # A flagged hour can have some sales. Preserve them as a lower bound,
        # retain observed values outside [06,22) and never recycle imputed donors.
        mean = np.divide(total, count, out=np.zeros_like(total), where=count > 0)
        extra = np.maximum(0, mean - hours[:, t])
        daily[:, t] += np.where(mask[:, t], extra, 0).sum(axis=1)
        for day, sign in ((t, 1), (t - 28, -1)):
            if day >= 0:
                valid = ~mask[:, day]
                total += sign * np.where(valid, hours[:, day], 0)
                count += sign * valid
    return replace(history.train, sales=daily)


def stock_forecast(history, responses=()):
    """Replay trusted keeper responses. No replies reproduces the inferred arm."""
    mask = infer_stockouts(history.hourly)
    rows = {key: i for i, key in enumerate(history.train.pairs)}
    for reply in responses:
        if reply is None:
            continue
        split, store, product, on, field = reply["source"]
        hours = reply["hours"]
        if (
            split != "train"
            or field != "hours_stock_status"
            or type(store) is not int
            or type(product) is not int
            or any(type(h) is not int or not OPEN <= h < CLOSE_HOUR for h in hours)
        ):
            raise ValueError("Malformed stockout response")
        day = _day_index(on, history.issue, mask.shape[1])
        mask[rows[store, product], day] = np.isin(np.arange(OPEN, CLOSE_HOUR), hours)
    return predict(rebuild(history, mask), history.calendar, issue=history.issue)["past_activity"]


def stock_acquire(history, keeper, policy, budget):
    """Run policy(history, answer). Count misses too, and replay only logged replies."""
    if (
        history.train.pairs != keeper.pairs
        or history.issue != keeper.issue
        or keeper.out.shape != history.hourly.shape
        or type(budget) is not int
        or budget < 0
    ):
        raise ValueError("Mismatched keeper or invalid budget")
    replies = []

    def answer(person, question, options, at):
        if len(replies) >= budget:
            raise ValueError("Stockout question budget exhausted")
        receipt = keeper.answer(person, question, options, at)
        replies.append(receipt)
        return None if receipt is None else receipt.copy()

    # Prevent accidental edits by a policy. This is a simulation in one process.
    def readonly(array):
        view = array.view()
        view.flags.writeable = False
        return view

    t = history.train
    public = Panel(t.pairs, readonly(t.sales), readonly(t.holiday), readonly(t.activity))
    policy(
        StockHistory(public, readonly(history.hourly), readonly(history.calendar), history.issue),
        answer,
    )
    return stock_forecast(history, replies), replies


def stock_scores(observed, predicted, keep):
    """Wang et al. equations (4) and (5), daily. Positive WPE means overprediction."""
    if (
        keep.dtype != bool
        or observed.ndim != 2
        or observed.shape != keep.shape
        or predicted.shape != keep.shape
        or not np.isfinite(predicted).all()
    ):
        raise ValueError("Expected aligned daily sales, predictions and mask")
    sales = np.where(keep, observed, 0).sum(axis=0)
    denom = sales.sum()
    if not np.isfinite(denom) or denom <= 0:
        raise ValueError("Need positive total observed sales")
    error = np.where(keep, predicted - observed, 0)
    out = {}
    for key, errors in (("wape", np.abs(error)), ("wpe", error)):
        out[key] = float(errors.sum() / denom)
        # Additional sensitivity matching the publisher's SSA date weighting.
        out["equal_date_" + key] = (
            float(np.mean(errors.sum(axis=0) / sales)) if (sales > 0).all() else None
        )
    return out


def _stock_target(history, root):
    if history.issue != CLOSE:
        raise ValueError("The published evaluation week follows 25 June")
    target, _, out = _hourly_panel("eval", root)
    if target.pairs != history.train.pairs or not np.array_equal(target.holiday, history.calendar):
        raise ValueError("Evaluation pairs or calendar differ from forecast")
    return target.sales, out


def _stock_cohorts(observed, out):
    return {"in_stock": ~out.any(axis=2), "all": np.ones_like(observed, bool)}


def score_stock_forecast(history, predicted, root=ROOT):
    """Evaluator only. Use after stock_acquire for the same two target cohorts."""
    observed, out = _stock_target(history, root)
    return {
        cohort: stock_scores(observed, predicted, keep)
        for cohort, keep in _stock_cohorts(observed, out).items()
    }


def evaluate_stockouts(root=ROOT, *, rolling=False):
    """The evaluator alone selects eligible targets after issuing all forecasts."""
    history, keeper = stock_history(root)
    train = history.train
    inferred = infer_stockouts(history.hourly)
    histories = {
        "raw": train,
        "inferred": rebuild(history, inferred),
        "annotated": rebuild(history, keeper.out),
    }
    report = {
        "revision": REVISION,
        "train_pair_days": int(train.sales.size),
        "annotated_hours_with_sales": int((keeper.out & (history.hourly > 0)).sum()),
        "history_uplift": {
            arm: float(panel.sales.sum() / train.sales.sum() - 1)
            for arm, panel in histories.items()
        },
        "annotated_hours": int(keeper.out.sum()),
        "inferred_hours": int(inferred.sum()),
        "overlap_hours": int((inferred & keeper.out).sum()),
        "issues": {},
    }
    # Rebuilding is strictly causal, so each prefix is identical to a separate fit.
    for n in (62, 69, 76, 83) if rolling else (90,):
        issue = CLOSE - timedelta(days=90 - n)
        week = slice(n, n + 7)
        calendar = history.calendar if n == 90 else train.holiday[:, week].copy()
        forecasts = {}
        for arm, panel in histories.items():
            prefix = Panel(
                panel.pairs,
                panel.sales[:, :n].copy(),
                panel.holiday[:, :n].copy(),
                panel.activity[:, :n].copy(),
            )
            forecasts[arm] = predict(prefix, calendar, issue=issue)["past_activity"]
        if n == 90:
            observed, out = _stock_target(history, root)
        else:
            observed, out = train.sales[:, week], keeper.out[:, week]
        result = {}
        for cohort, keep in _stock_cohorts(observed, out).items():
            scores = {a: stock_scores(observed, p, keep) for a, p in forecasts.items()}
            result[cohort] = {
                "pair_days": int(keep.sum()),
                "pairs": int(keep.any(axis=1).sum()),
                "scores": scores,
                "gain_over_inferred": 1 - scores["annotated"]["wape"] / scores["inferred"]["wape"],
            }
        report["issues"][issue.isoformat()] = result
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="Fetch the two pinned files")
    parser.add_argument("--rolling", action="store_true", help="Earlier training origins only")
    parser.add_argument("--stockouts", action="store_true", help="Compare stockout histories")
    args = parser.parse_args()
    if args.download:
        download()
    if args.stockouts:
        results = evaluate_stockouts(rolling=args.rolling)
    else:
        results = rolling(read_panel("train")) if args.rolling else evaluate()
    print(json.dumps(results, indent=2, allow_nan=False))
