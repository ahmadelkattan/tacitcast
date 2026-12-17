"""Research-only GIFT-Eval-CTX replay, using the released point forecasts.

Liu et al. (2026), https://arxiv.org/html/2610.17794v2, Appendices B and D.
Salesforce/GiftEvalCTX carries Apache-2.0 metadata and research-only text.
The benchmark's effects describe the realised future. Only the evaluator sees
the targets and reference scores. No data or reference forecasts are bundled.
"""

import argparse
import json
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

import numpy as np

from effects import Effect, adjust

ROOT = Path("build/gift")
REVISION = "9eff5f83f83f7861310579662b11f14a8ff0331c"
URL = f"https://huggingface.co/datasets/Salesforce/GiftEvalCTX/resolve/{REVISION}"
DATA = "structured_effects"
BASE = "chronos_2"
NAIVE = "seasonal_naive"
AGENT = "moirai_agent_hist_macro_micro"
SHA256 = {
    DATA: "3b12d74ee90d21ec9a8dabd98ff69bda99d591099acffe9345320578e8c23248",
    BASE: "c05f8c5c8ddc8f5f8c4bd04501e33867132e7cc649138f76218691c67b58bf22",
    NAIVE: "2c389d6cd3119d55ac14c1240d7de132028a908e61baaa23594e73973fb5f5b4",
    AGENT: "803b3abfbfae3e41cc542cf2c5e42ad02bdc1ef0ad0ed4fddae835113f07e4c2",
    "moirai_2_rules": "8d3ed8e1a956a939abc00317468b955a070f2302b32495c4c126f41c0e76c619",
}
KEY = ["dataset", "term", "item_id", "window_id"]
RETAIL = {"hierarchical_sales/D", "restaurant"}
# The released metric uses lag one, including for daily store sales.
# https://github.com/SalesforceAIResearch/gift-eval-ctx/blob/1d929916eb3217fcbcbafd33154d1a86dff61ac8/src/gift_eval_ctx/metrics.py
LAG = {"D": 1, "H": 24, "15T": 96, "10T": 144, "5T": 288, "10S": 360}


def _verified(name, root, download):
    path = root / f"{name}.parquet"
    if not path.exists() and download:
        directory = "data" if name == DATA else f"eval/{name}"
        with urlopen(f"{URL}/{directory}/{path.name}", timeout=180) as response:
            payload = response.read()
    else:
        payload = path.read_bytes()
    if sha256(payload).hexdigest() != SHA256[name]:
        raise ValueError(f"GIFT-Eval-CTX SHA-256 mismatch for {name}")
    if not path.exists():
        root.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
    return path


def _index(table):
    keys = list(zip(*(table[c].to_pylist() for c in KEY), strict=True))
    index = {k: i for i, k in enumerate(keys)}
    if len(index) != len(keys):
        raise ValueError("Duplicate GIFT-Eval-CTX key")
    return index


def _subset(keys):
    """Prespecified local-model sensitivity. Sampling sees identifiers only."""
    strata = defaultdict(list)
    for k in keys:
        strata[k[:2]].append(k)  # release dataset identifier includes the frequency

    def rank(key):
        return sha256(json.dumps(key, separators=(",", ":")).encode()).digest()

    return {
        k
        for (dataset, _), group in strata.items()
        for k in (group if dataset in RETAIL else sorted(group, key=rank)[:5])
    }


def load(root=ROOT, *, download=False, subset=False):
    """Join all methods one-to-one. Exclude the annotation agents' TSFM average."""
    import pyarrow.parquet as pq

    columns = [
        "history",
        "n_history",
        "future",
        "n_horizon",
        "frequency",
        "macro",
        "micro",
    ]
    windows = pq.read_table(_verified(DATA, root, download), columns=KEY + columns)
    keys = _index(windows)
    selected = _subset(keys) if subset else keys
    if len(keys) != 10000 or len(selected) != (589 if subset else 10000):
        raise ValueError("Unexpected GIFT-Eval-CTX population")
    methods = {}
    for name in SHA256:
        if name != DATA:
            table = pq.read_table(
                _verified(name, root, download), columns=KEY + ["forecast", "mase"]
            )
            index = _index(table)
            if index.keys() != keys.keys():
                raise ValueError(f"Unmatched GIFT-Eval-CTX keys for {name}")
            methods[name] = table, index

    # Convert Arrow list columns a row at a time to keep memory bounded.
    for key, i in keys.items():
        if key in selected:
            row = {c: windows[c][i].as_py() for c in columns}
            if (
                len(row["history"]) != row["n_history"]
                or len(row["future"]) != row["n_horizon"]
            ):
                raise ValueError(f"Bad series length for {key}")
            references = {}
            for name, (table, index) in methods.items():
                j = index[key]
                references[name] = (
                    table["forecast"][j].as_py(),
                    table["mase"][j].as_py(),
                )
            yield key, row, references


def translate(history, horizon, macro, micro):
    """Return effects and inclusive masks using the three rules from Appendix D.1.

    Trend and seasonality lack a unique magnitude or phase. Recurrent events
    lack component times. Seasonal changes use different intensity units.
    Leave these unresolved, and retain every such window in the comparison.
    """
    x = np.asarray(history, float)
    finite = x[np.isfinite(x)]
    if not len(finite) or np.isinf(x).any() or horizon <= 0:
        raise ValueError("Invalid history or horizon")
    low, span = float(finite.min()), float(np.ptp(finite))

    def level(value):
        if type(value) not in (int, float) or not np.isfinite(value):
            raise ValueError("Expected a finite normalized level")
        return low + span * value / 100

    lo, hi = map(level, macro["level_range"])
    if lo > hi:
        raise ValueError("Reversed range")
    bounds = Effect(
        kind="bounds",
        tier="computed",
        unit="level",
        value=lo,
        upper=hi,
        shape="flat",
        source="macro",
        quote=json.dumps(macro),
    )
    edits = [(bounds, np.ones(horizon, bool))]
    # First settle permanent shifts chronologically, then superimpose temporary
    # deviations in source order. A later overlapping effect may overwrite a peak.
    shifts, excursions = [], []
    for i, event in enumerate(micro):
        a, b = event["start"], event["end"]
        if type(a) is not int or type(b) is not int or not 0 <= a <= b < horizon:
            raise ValueError("Invalid event interval")
        kind, subtype = event["family"], event["subtype"]
        if kind == "mean_shift":
            shifts.append((a, i, "settle"))
        elif kind == "excursion" and subtype in {"impulse", "sustained"}:
            excursions.append((a, i, "bump"))
        elif kind != "seasonal_change" and (kind, subtype) != (
            "excursion",
            "recurrent",
        ):
            raise ValueError("Unrecognized effect type")
    for a, i, shape in sorted(shifts) + excursions:
        event = micro[i]
        if event["direction"] not in {"up", "down"}:
            raise ValueError("Missing or invalid event direction")
        effect = Effect(
            kind=event["family"],
            tier="computed",
            unit="level",
            shape=shape,
            value=level(event["intensity"]),
            direction=event["direction"],
            source=f"micro[{i}]",
            quote=json.dumps(event),
        )
        mask = np.zeros(horizon, bool)
        mask[a : event["end"] + 1] = True
        edits.append((effect, mask))
    return edits


def correct(point, edits):
    """The input is a median point forecast. No target, score or cross-model data."""
    paths = np.array([point], float)
    if paths.ndim != 2 or not np.isfinite(paths).all():
        raise ValueError("Expected a finite point forecast")
    for effect, mask in edits:
        if mask.shape != (paths.shape[1],):
            raise ValueError("Mismatched effect horizon")
        paths = adjust(paths, mask, effect)
    return paths[0]


def scale(history, frequency):
    """Publisher removes gaps before differencing and floors scale at 1e-8."""
    x = np.asarray(history, float)
    x = x[~np.isnan(x)]
    lag = LAG[frequency]
    if len(x) <= 1:
        return 1e-8
    if lag >= len(x):
        lag = 1
    return max(1e-8, float(np.mean(np.abs(x[lag:] - x[:-lag]))))


def mase(future, point, denominator):
    y, p = np.asarray(future, float), np.asarray(point, float)
    if (
        y.ndim != 1
        or y.shape != p.shape
        or not np.isfinite(p).all()
        or np.isinf(y).any()
        or not np.isfinite(y).any()
        or not np.isfinite(denominator)
        or denominator <= 0
    ):
        raise ValueError("Invalid forecast, target or MASE denominator")
    return float(np.nanmean(np.abs(y - p)) / denominator)


def aggregate(groups):
    """Appendix D.3 gives equal weight to strata, even when sizes differ."""
    means = [np.mean(rows, axis=0) for rows in groups.values()]
    values = np.asarray(means)
    if not means or not np.isfinite(values).all() or (values[:, 0] <= 0).any():
        raise ValueError("Missing results or zero seasonal-naive group mean")
    relative = values / values[:, :1]
    with np.errstate(divide="ignore"):  # an exact group forecast yields zero
        return np.exp(np.mean(np.log(relative), axis=0)).tolist()


def evaluate(*, download=False, local=None):
    """Primary analysis uses all released medians. A local model uses 589 paired keys."""
    groups = defaultdict(list)
    counts, coverage, changed = Counter(), Counter(), Counter()
    discrepancies = defaultdict(float)
    names = [NAIVE, BASE, BASE + "_effects", "moirai_2_rules", AGENT]
    if local is not None:
        names += ["local", "local_effects"]
    for key, row, refs in load(download=download, subset=local is not None):
        dataset, term = key[:2]
        x = np.asarray(row["history"], float)
        macro, micro = json.loads(row["macro"]), json.loads(row["micro"])
        counts.update(
            e["subtype"] if e["family"] == "excursion" else e["family"] for e in micro
        )
        edits = translate(x, row["n_horizon"], macro, micro)
        intervals = [mask for _, mask in edits[1:]]
        coverage["windows_with_bounds_only"] += int(not intervals)
        coverage["two_step_excursions"] += sum(
            effect.kind == "excursion" and int(mask.sum()) == 2
            for effect, mask in edits
        )
        coverage["windows_with_overlapping_intervals"] += int(
            len(intervals) > 1 and np.any(np.sum(intervals, axis=0) > 1)
        )
        points = {k: v[0] for k, v in refs.items()}
        if local is not None:
            paths = local(x.copy(), row["n_horizon"])
            # Median of the same 100 interpolated ranks as the Dr-CiK comparison.
            points["local"] = np.median(paths, axis=0)
        for base in [BASE, "local"] if local is not None else [BASE]:
            result = correct(points[base], edits)
            changed[base] += int(not np.array_equal(result, points[base]))
            points[base + "_effects"] = result

        # Score only after forecast execution. Recompute every reference MASE,
        # including the denominator method, from the published point vectors.
        divisor = scale(x, row["frequency"])
        scores = {name: mase(row["future"], points[name], divisor) for name in names}
        for name, (_, saved) in refs.items():
            discrepancies[name] = max(discrepancies[name], abs(scores[name] - saved))
        group = (dataset, row["frequency"], term)
        groups[group].append([scores[n] for n in names])

    table = {}
    for part in ("overall", "short", "medium", "long", "retail"):
        block = {
            k: rows
            for k, rows in groups.items()
            if part == "overall"
            or k[2] == part
            or (part == "retail" and k[0] in RETAIL)
        }
        table[part] = {
            "windows": sum(map(len, block.values())),
            "strata": len(block),
            "relative_mase": dict(zip(names, aggregate(block), strict=True)),
        }
    if max(discrepancies.values()) > 1e-8:
        raise ValueError("Reference MASE disagrees with publisher scores")
    if len(groups) != 78 or table["retail"]["windows"] != 227:
        raise ValueError("Missing strata or retail windows")
    return {
        "table": table,
        "micro": counts,
        "coverage": coverage,
        "changed": changed,
        "max_abs_reference_mase_difference": discrepancies,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--download",
        action="store_true",
        help="Fetch missing files and any requested local model",
    )
    parser.add_argument(
        "--local", help="Use a local predictor on the 589 paired keys, e.g. timesfm"
    )
    args = parser.parse_args()
    model = None
    if args.local:
        from .pretrained import predictor

        model = predictor(args.local, download=args.download)
    report = evaluate(download=args.download, local=model)
    report["local_model"] = args.local
    print(json.dumps(report, indent=2, allow_nan=False))
