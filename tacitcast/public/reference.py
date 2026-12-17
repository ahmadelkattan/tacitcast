"""Rescore published point forecasts on the development cases we can verify.

The site uses its own task IDs. Match on the inputs, then verify the entire
target before scoring. The site's means and standard deviations do not
determine empirical CRPS. No website data is used for fitting or retrieval.
"""

import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path
from statistics import mean

import numpy as np

from public.data import load
from public.forecast import forecast
from public.harness import Result
from public.metrics import score

SITE = Path("build/official")
REVISION = "d9ef0455c2ea01ee79a044d559169ccacdc8f0d2"
DIGEST = "0fb6ab517f6347694abbe43ad2acf97f71a9c106e84ff1fbd80a80fc94a1e798"


def _site(site):
    revision = subprocess.check_output(
        ["git", "-C", str(site), "rev-parse", "HEAD"], text=True
    ).strip()
    if revision != REVISION:
        raise ValueError(f"Expected ServiceNow/Dr-CiK at {REVISION}")
    folder = site / "docs/data"
    paths = [folder / "task_forecasts.json", *sorted((folder / "tasks").glob("*.json"))]
    digest = sha256()
    blobs = []
    for path in paths:
        blob = path.read_bytes()
        digest.update(path.name.encode() + b"\0" + sha256(blob).digest())
        blobs.append(blob)
    if digest.hexdigest() != DIGEST:
        raise ValueError("Unexpected site forecasts or task pages")
    return json.loads(blobs[0])["tasks"], [json.loads(b) for b in blobs[1:]]


def align(records, pages):
    """Return unique site → development matches, rejecting every ambiguity."""
    public = {}
    for record in records:
        if record.target:
            t = record.task
            key = t.description, t.past, t.history, t.future
            if key in public:
                raise ValueError("Ambiguous development inputs")
            public[key] = record
    matches = {}
    for page in pages:
        s = page["series"]
        key = (
            page["metadata"]["targetDescription"],
            tuple(s["historyTimestamps"]),
            tuple(s["historyValues"]),
            tuple(s["futureTimestamps"]),
        )
        record = public.pop(key, None)
        if record is None or page["id"] in matches:
            raise ValueError("Missing or repeated site match")
        if tuple(s["futureValues"]) != record.target:
            raise ValueError("Site target differs from archive")
        matches[page["id"]] = record
    return matches


def compare(site=SITE):
    forecasts, pages = _site(site)
    matches = align(load(), pages)
    if len(matches) != 175 or len(forecasts) != 199 or not matches.keys() <= forecasts.keys():
        raise ValueError("Unexpected development coverage")
    results = {}
    for name in sorted(matches):
        record = matches[name]
        for context, models in forecasts[name]["contexts"].items():
            for model, row in models.items():
                if row["pointForecastKind"] != "mean" or row["sampleCount"] != 25:
                    raise ValueError("Expected published sample means")
                errors = score([row["mean"]], record.target)
                results.setdefault((context, model), []).append((errors["sMAE"], errors["sRMSE"]))
    if any(len(values) != len(matches) for values in results.values()):
        raise ValueError("Unequal reference cohorts")
    summary = {}
    for (context, model), values in results.items():
        mae, rmse = zip(*values)
        summary[f"{context}/{model}"] = {"n": len(values), "sMAE": mean(mae), "sRMSE": mean(rmse)}
    return summary


def diagnose(site=SITE):
    """Post hoc point-score sensitivity, isolated from the locked primary experiment."""
    forecasts, pages = _site(site)
    matches = align(load(), pages)
    values = {"primary": [], "signed25": [], "nonnegative25": []}
    negative_history = negative_mean = 0
    for seed, (name, r) in enumerate(matches.items()):
        negative_history += int(min(r.task.history) < 0)
        negative_mean += int(min(forecasts[name]["contexts"]["no_context"]["naive"]["mean"]) < 0)
        base, _ = forecast(r.task, Result((), (), ()))
        values["primary"].append(score(base, r.target))
        # Same increments for both versions, forty independent 25-path replicates per task.
        rng = np.random.default_rng(seed)
        steps = rng.choice(np.diff(r.task.history), size=(1000, len(r.target)))
        for sample in np.split(r.task.history[-1] + steps.cumsum(1), 40):
            values["signed25"].append(score(sample, r.target))
            values["nonnegative25"].append(score(sample.clip(min=0), r.target))
    return {
        "negative_history": negative_history,
        "negative_published_means": negative_mean,
        "point_scores": {
            k: {m: mean(row[m] for row in rows) for m in ["sMAE", "sRMSE"]}
            for k, rows in values.items()
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--diagnose", action="store_true")
    print(
        json.dumps(
            diagnose() if parser.parse_args().diagnose else compare(), sort_keys=True, indent=2
        )
    )
