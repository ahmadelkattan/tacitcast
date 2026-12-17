"""Local CPU forecasts. The v2 command predicts only the fixed design cohort.

No implicit downloads. Checkpoint digests pin the exact upstream revisions.
The rows of a returned array are *common marginal ranks*, not joint paths.
"""

import argparse
import json
from hashlib import file_digest
from pathlib import Path
from shutil import copyfileobj
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

import numpy as np

from .forecast import PATHS

ROOT = Path("build/models")
# Each checkpoint remains subject to its own terms. In particular TiRex is
# under the NXAI Community License and is an optional comparison only.
CHECKPOINTS = {
    "chronos2": (
        "amazon/chronos-2",
        "29ec3766d36d6f73f0696f85560a422f50e8498c",
        {
            "config.json": "ef1143bfdc9c0376d9a056eefca46cb4b1ec3d0ffacd541ff56feb40fb708031",
            "model.safetensors": "ddcda3c7508bf2528087723e98a20707cc04b7f370ae275a9fd88078ddba4f42",
        },
    ),
    "bolt": (
        "amazon/chronos-bolt-base",
        "5d9f166d69f47aef3401367a7b842e78fe97b121",
        {
            "config.json": "46f7e7e695569f67b06178faa4f236c281392945aa2d1bdf844442e57155530b",
            "model.safetensors": "31f875483a3215bc6880a0837ea608a13ce55f88ad90538c3cdd0b29aeb60b36",
        },
    ),
    "timesfm": (
        "google/timesfm-2.5-200m-pytorch",
        "1d952420fba87f3c6dee4f240de0f1a0fbc790e3",
        {
            "config.json": "cd3315b760d5cc7e278d7afdf41b897031ced888fc6c115bd9b3ac0ea2c47408",
            "model.safetensors": "2f776efe6245e42b24bc4153ffdf61810140210e4bd3b01fb21f7aa779ab6ce8",
        },
    ),
    "tirex": (
        "NX-AI/TiRex",
        "43ebaaff068c1390785c387b3e5178df3f4c92ca",
        {
            "LICENSE": "1e5c072a7193944da8366ebbdf857e572eb6ce5916a219ee66961749d92a0e4e",
            "model.ckpt": "b8c3f5a036c63272ce4b91c00187e26922a394cb6cb49d4e16db070ad0422314",
        },
    ),
}

# PWD v1 used a different pipeline version and the Tiny checkpoint.
REV = "a0e552de83495b5c28c14c71c374f3e33280b340"
FOLDER = Path("build/bolt")
FILES = {
    "config.json": "278f0086733031635fb1c861cb01c1bad6477420c7fcb19381a2993e335785e0",
    "model.safetensors": "75068728d376d2bec670379eeef4bfb4d24c0cfe24d957451f8d19b447030a32",
}


def _verify(path, digest):
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError(f"Unexpected checkpoint digest for {path}")


def _checkpoint(folder, repo, revision, files, download):
    for name, digest in files.items():
        path = folder / name
        if path.is_file() or not download:
            _verify(path, digest)
            continue
        folder.mkdir(parents=True, exist_ok=True)
        url = f"https://huggingface.co/{repo}/resolve/{revision}/{name}"
        # Never leave a partial model under the final path.
        with NamedTemporaryFile(dir=folder, delete=False) as out:
            temp = Path(out.name)
            try:
                with urlopen(url, timeout=120) as response:
                    copyfileobj(response, out)
                out.flush()
                _verify(temp, digest)
                temp.replace(path)
            finally:
                temp.unlink(missing_ok=True)
    return folder


def weights(download=False):
    _checkpoint(FOLDER, "amazon/chronos-bolt-tiny", REV, FILES, download)


def paths(quantiles, levels=None):
    """Sort crossing quantiles at each step. Interpolate, with flat tails."""
    levels = np.arange(1, 10) / 10 if levels is None else np.asarray(levels, float)
    q = np.asarray(quantiles, float)
    if (
        levels.ndim != 1
        or q.ndim != 2
        or not q.size
        or q.shape[0] != len(levels)
        or not np.isfinite(q).all()
        or not (np.diff(levels) > 0).all()
        or not (0 < levels[0] <= levels[-1] < 1)
    ):
        raise ValueError("Expected finite quantiles × horizon and increasing levels in (0, 1)")
    ranks = (np.arange(PATHS) + 0.5) / PATHS
    return np.column_stack([np.interp(ranks, levels, np.sort(column)) for column in q.T])


def _covariates(mapping, length):
    result = {}
    for key, series in mapping.items():
        x = np.asarray(series, dtype=np.float32)
        if not isinstance(key, str) or not key or x.shape != (length,) or not np.isfinite(x).all():
            raise ValueError("Expected named finite numeric covariates aligned to the clock")
        result[key] = x
    return result


class _Predictor:
    def __init__(self, name, model):
        self.name = name
        self.model = model

    def __call__(self, history, horizon, *, past_covariates=None, future_covariates=None):
        """One univariate history. Only Chronos-2 accepts known future covariates."""
        x = np.array(history, dtype=np.float32)
        if x.ndim != 1 or not np.isfinite(x).any() or np.isinf(x).any():
            raise ValueError("Expected a univariate history with at least one observation")
        if type(horizon) is not int or horizon <= 0:
            raise ValueError("Expected a positive integer horizon")
        inputs = x
        if past_covariates is not None or future_covariates is not None:
            if self.name != "chronos2" or not past_covariates:
                raise ValueError("Only Chronos-2 accepts covariates, with historical observations")
            past = _covariates(past_covariates, len(x))
            future = _covariates(future_covariates or {}, horizon)
            if not future.keys() <= past.keys():
                raise ValueError("Every future covariate needs past observations")
            inputs = {"target": x, "past_covariates": past, "future_covariates": future}

        if self.name == "chronos2":
            pred = self.model.predict([inputs], prediction_length=horizon, cross_learning=False)
            samples = paths(pred[0][0].numpy(), self.model.quantiles)
        elif self.name == "bolt":
            import torch

            # v2.3.2 extends predictions beyond 64 steps by unrolling all deciles.
            pred = self.model.predict(
                torch.from_numpy(x), prediction_length=horizon, limit_prediction_length=False
            )
            samples = paths(pred[0].numpy(), self.model.quantiles)
        elif self.name == "timesfm":
            import timesfm

            # As in the checkpoint card, including the sign check on observed inputs.
            self.model.compile(
                timesfm.ForecastConfig(
                    max_context=max(1024, len(x)),
                    max_horizon=max(256, horizon),
                    normalize_inputs=True,
                    use_continuous_quantile_head=True,
                    force_flip_invariance=True,
                    infer_is_positive=True,
                    fix_quantile_crossing=True,
                )
            )
            _, pred = self.model.forecast(horizon=horizon, inputs=[x])
            # The first column is a point forecast, not an extra quantile.
            samples = paths(pred[0, :, 1:].T)
        else:
            pred, _ = self.model.forecast(context=x, output_type="numpy", prediction_length=horizon)
            samples = paths(pred[0].T, self.model.config.quantiles)
        if samples.shape != (PATHS, horizon):
            raise ValueError("Model returned the wrong horizon")
        return samples

    def batch(self, histories, horizon):
        """Keep each series isolated and numerically identical to a single call."""
        return np.stack([self(history, horizon) for history in histories])


def predictor(name, *, download=False):
    """Load a pinned model once, suitable for public.forecast's method argument."""
    if name not in CHECKPOINTS:
        raise ValueError("Unknown pretrained model")
    folder = _checkpoint(ROOT / "weights" / name, *CHECKPOINTS[name], download)
    import torch

    torch.set_num_threads(1)
    if name in ("chronos2", "bolt"):
        from chronos import BaseChronosPipeline

        model = BaseChronosPipeline.from_pretrained(
            str(folder), local_files_only=True, device_map="cpu"
        )
    elif name == "timesfm":
        import timesfm

        model = timesfm.TimesFM_2p5_200M_torch(torch_compile=False)
        model.load_checkpoint(str(folder))
    else:
        import sys
        from contextlib import redirect_stdout

        from tirex import TiRexZero

        with redirect_stdout(sys.stderr):  # The upstream loader prints its status.
            model = TiRexZero.from_pretrained(
                str(folder / "model.ckpt"), backend="torch", device="cpu"
            ).eval()
    return _Predictor(name, model)


def design(name, download=False):
    """Predict design histories only. Identical histories can have distinct targets."""
    from .data import cohort
    from .metrics import score

    rows = cohort("design")
    predict = predictor(name, download=download)
    cached, predictions = {}, {}
    for r in rows:
        key = r.task.history, len(r.task.future)
        if key not in cached:
            cached[key] = predict(*key)
        predictions[r.task.id] = cached[key]
    scores = [score(predictions[r.task.id], r.target) for r in rows]
    np.savez_compressed(ROOT / f"{name}.npz", **predictions)
    return {
        "model": name,
        "tasks": len(rows),
        "inputs": len(cached),
        **{k: float(np.mean([s[k] for s in scores])) for k in scores[0]},
    }


def run(download=False):
    """Reproduce PWD v1 with the old Tiny environment, separately from v2."""
    import torch
    from chronos import BaseChronosPipeline

    from .data import load
    from .evaluate import ARMS, EMPTY, _aggregate
    from .forecast import forecast
    from .metrics import paired, score
    from .model import Client
    from .record import context

    weights(download)
    torch.set_num_threads(1)
    pipeline = BaseChronosPipeline.from_pretrained(str(FOLDER), local_files_only=True)

    def predict(history, horizon):
        output = pipeline.predict(
            torch.tensor(history, dtype=torch.float32),
            prediction_length=horizon,
            limit_prediction_length=False,
        )
        return paths(output[0].numpy())

    rows = [r for r in load() if r.target]
    table = {}
    for arm in ARMS:
        scores = []
        for r in rows:
            result = EMPTY if arm == "history" else context(r, arm, Client())
            samples, _ = forecast(r.task, result, predict)
            scores.append(score(samples, r.target))
        current = [s["sCRPS"] for s in scores]
        if arm == "history":
            baseline = current
        table[arm] = dict(
            **_aggregate(scores), **paired([r.task.history for r in rows], baseline, current)
        )
    return table


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=CHECKPOINTS, default="chronos2")
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    print(json.dumps(design(args.model, args.download), indent=2, allow_nan=False))
