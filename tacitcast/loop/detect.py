"""Rolling-origin diagnosis and forward questions. Everything ends at issue."""

from dataclasses import asdict, dataclass
from datetime import datetime

import numpy as np

from .types import Need


@dataclass(frozen=True)
class Fold:
    start: int
    end: int
    loss: float
    votes: tuple[float | None, ...]
    explanation: str


def crps(x, y):
    # Mean empirical CRPS per clock tick, still in observation units.
    n = len(x)
    spread = (2 * np.arange(n) + 1 - n) @ np.sort(x, axis=0) / n**2
    return np.abs(x - y).mean(axis=0) - spread


def origins(t):
    n = len(t.history)
    size = min(max(2, n // 6), max(t.period, len(t.future)), 128)
    return [(n - j * size, n - (j - 1) * size) for j in (3, 2, 1) if n - j * size >= 4]


def backtests(t, model, peers=()):
    """Peers, if supplied, must be as-of histories aligned to this clock."""
    h = np.array(t.history)
    for begin, end in origins(t):
        past, y = h[:begin], h[begin:end]
        if not np.isfinite(past).any() or not np.isfinite(y).any():
            continue
        x = model(past, end - begin)
        mean = x.mean(0)
        scale = max(float(np.nanmean(abs(past))), 1e-8)
        error = np.abs(y - mean)
        bad = (y < np.quantile(x, 0.05, axis=0)) | (y > np.quantile(x, 0.95, axis=0))
        loss = float(np.nanmean(crps(x, y)) / scale)
        # Repeated outside-band errors. Compare against same phase and weekday.
        stat = float(
            min(1, bad.mean() * 3) * (1 if (bad[1:] & bad[:-1]).any() else 0.4)
        )
        phase = np.resize(past[-t.period :], len(y))
        days = np.array([datetime.fromisoformat(s).weekday() for s in t.past[:end]])
        calendar = np.array(
            [
                np.nanmedian(past[days[:begin] == d])
                if (days[:begin] == d).any()
                else np.nanmedian(past)
                for d in days[begin:end]
            ]
        )
        mae = float(np.nanmean(error))
        seasonal = float(mae > 0 and np.nanmean(abs(phase - y)) > 0.75 * mae)
        weekday = float(mae > 0 and np.nanmean(abs(calendar - y)) > 0.75 * mae)
        quality = float(
            (~np.isfinite(y)).any()
            or (y == 0).mean() > (past == 0).mean() + 0.25
            or np.nanmax(error) > max(4 * np.nanstd(past), scale * 0.8)
        )
        peer = None
        if peers:
            shifts = [
                np.nanmean(p[begin:end]) - np.nanmean(p[begin - len(y) : begin])
                for p in peers
                if len(p) >= end
            ]
            if shifts:
                peer = float(
                    np.sign(np.median(shifts)) != np.sign(np.nanmean(y - mean))
                )
        evidence = {
            "start": t.past[begin],
            "end": t.past[end - 1],
            "sCRPS": round(loss, 5),
            "outside90": round(float(bad.mean()), 3),
            "mean_prediction": round(float(mean.mean()), 5),
            "observed_mean": round(float(np.nanmean(y)), 5),
            "peak_error": t.past[begin + int(np.nanargmax(error))],
        }
        yield begin, end, loss, (stat, seasonal, weekday, quality, peer), evidence


JUDGE = """You diagnose a forecast using only completed history. For each backtest segment in order, assess whether the missed pattern needs a person to explain a distortion, event or measurement fault. A stable seasonal pattern, known calendar effect or ordinary noise needs no investigation. Give a probability between 0 and 1 and a few search words. Then propose the most valuable single concrete forward question about changes to this variable during the upcoming window. Do not invent dates, names or outcomes. Include expected mechanisms and synonyms for searching. Return {"segments":[{"p":0.7,"terms":"outage logs"}],"forward":"What scheduled ...?","terms":"maintenance closure special event"}."""


def diagnose(t, model, client, peers=()):
    tests = list(backtests(t, model, peers))
    h = np.array(t.history)
    data = {
        **t.brief(),
        "history": [round(float(v), 5) if np.isfinite(v) else None for v in h[-420:]],
        "segments": [test[-1] for test in tests],
    }
    raw = client.request("detect", JUDGE, data, tokens=500)
    items = raw.get("segments")
    folds = []
    for i, (a, b, loss, votes, _) in enumerate(tests):
        item = (
            items[i]
            if isinstance(items, list) and len(items) > i and isinstance(items[i], dict)
            else {}
        )
        p = item.get("p")
        ai = float(p) if type(p) in (float, int) and 0 <= p <= 1 else 0.0
        folds.append(Fold(a, b, loss, votes + (ai,), str(item.get("terms", ""))[:100]))
    return (
        folds,
        str(raw.get("forward", "Any confirmed changes, when and how large?"))[:240],
        str(raw.get("terms", "event limit outage"))[:160],
    )


def probability(votes, weights):
    pairs = [(v, w) for v, w in zip(votes, weights, strict=True) if v is not None]
    return sum(v * w for v, w in pairs) / max(sum(w for _, w in pairs), 1e-12)


def cards(t, diagnosis, base, policy, *, ai_only=False, cap=True):
    folds, question, terms = diagnosis
    scale = max(float(np.nanmean(np.abs(t.history))), 1e-8)
    risk = float(np.mean(np.std(base, axis=0))) / scale
    common = {
        "series": f"{t.entity} / {t.variable}",
        "entity": t.entity,
        "variable": t.variable,
    }
    out = [
        Need(
            **common,
            start=t.future[0],
            end=t.future[-1],
            kind="change",
            question=question,
            value=round(max(0.05, risk), 6),
            terms=terms,
        )
    ]
    audit = []
    for fold in folds:
        p = fold.votes[-1] if ai_only else probability(fold.votes, policy["weights"])
        cut = policy["ai_cut" if ai_only else "cut"] if cap else 0.0
        keep = p > cut and fold.loss > 0
        audit.append({**asdict(fold), "score": p, "threshold": cut, "keep": keep})
        if keep:
            out.append(
                Need(
                    **common,
                    start=t.past[fold.start],
                    end=t.past[fold.end - 1],
                    kind="correction",
                    question="Which readings were distorted? Give the cause, exact window and fix.",
                    value=round(p * fold.loss, 6),
                    terms=fold.explanation + " anomaly error spike maintenance",
                )
            )
    return sorted(out, key=lambda c: -c.value), audit
