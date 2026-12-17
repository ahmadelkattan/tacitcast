"""Evaluate the frozen retail decisions after all predictions have been issued."""

import json
from hashlib import sha256
from pathlib import Path

import numpy as np

from public import retail

from .dlinear import PARAMETERS, REVISION
from .stock import issue


def order_cost(y, order):
    if (order < 0).any() or order.shape != y.shape or not np.isfinite(order).all():
        raise ValueError("Expected a complete nonnegative order")
    return 2 * np.maximum(y - order, 0) + np.maximum(order - y, 0)


def paired(stores, y, base, after, keep):
    """Aggregate paired reductions within stores before drawing clusters."""
    _, idx = np.unique(stores, return_inverse=True)

    def sums(x):
        return np.bincount(idx, weights=np.where(keep, x, 0).sum(axis=1))

    volume = sums(y)
    delta = sums(base - after)
    rng = np.random.default_rng(1731)
    n = len(volume)
    samples = []
    for _ in range(50):
        draw = rng.integers(n, size=(200, n))
        samples.extend(delta[draw].sum(axis=1) / volume[draw].sum(axis=1))
    return {
        "gain": float(delta.sum() / volume.sum()),
        "interval": np.quantile(samples, [0.025, 0.975]).tolist(),
    }


def evaluate(h, outputs):
    scores = {name: retail.score_stock_forecast(h, x) for name, x in outputs.items()}
    y, flags = retail._stock_target(h, retail.ROOT)
    stores = [s for s, _ in h.train.pairs]
    base = outputs["inferred"]
    for cohort, keep in retail._stock_cohorts(y, flags).items():
        for name, x in outputs.items():
            row = scores[name][cohort]
            row.update(
                pair_days=int(keep.sum()),
                order=float(order_cost(y, x)[keep].sum() / y[keep].sum()),
                wape_change=paired(stores, y, abs(y - base), abs(y - x), keep),
                order_change=paired(
                    stores, y, order_cost(y, base), order_cost(y, x), keep
                ),
            )
    return scores


def main():
    h, keeper = retail.stock_history()
    with np.load(PARAMETERS, allow_pickle=False) as saved:
        predictions, audit = issue(h, keeper, dict(saved))
    out = Path("build/loop")
    out.mkdir(exist_ok=True, parents=True)
    # Save the issued paths before opening the evaluation week.
    np.savez_compressed(out / "retail-paths.npz", **predictions)
    body = {
        "data": retail.REVISION,
        "model": REVISION,
        "weights": sha256(PARAMETERS.read_bytes()).hexdigest(),
        "audit": audit,
        "scores": evaluate(h, predictions),
    }
    path = out / "retail.json"
    path.write_text(json.dumps(body, indent=2, allow_nan=False) + "\n")
    print(path, audit)


if __name__ == "__main__":
    main()
