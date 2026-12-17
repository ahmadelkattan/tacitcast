"""FreshRetailNet DLinear recovery, separate from the frozen stack.

Use the authors' PyPOTS core for training. Replay one output channel with
the learned linear maps, so the public offline path needs no Torch runtime.
"""

import argparse
import importlib.util
import sys
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from public import retail

REVISION = "8af694a09a5a427d1d50648d348c022565a781f2"
UPSTREAM = Path("build/frn-base/latent_demand_recovery/pypots")
PARAMETERS = Path(__file__).parents[1] / "recordings" / "retail-loop" / "dlinear.npz"
FILES = {
    "utils.metrics": (
        "utils/metrics/error",
        "63841cd5ed269a26b5ab749e2cffd884f7826d09178fbca76622e10275a1d417",
    ),
    "nn.modules.autoformer": (
        "nn/modules/autoformer/layers",
        "e54ad4d401fb38383630a75088b78865ac4e50138d28300e082546c1afdba534",
    ),
    "nn.modules.dlinear": (
        "nn/modules/dlinear/backbone",
        "92404c1a8d38c0c16bc7b00d0c51f04f21e14fff9162d145fdfcdf26b8f69545",
    ),
    "nn.modules.saits": (
        "nn/modules/saits/loss",
        "75dee3abedebf258b8089c7835b51739b0d305bedc2eb4949ce0bfa4f791cdc3",
    ),
    "imputation.dlinear.core": (
        "imputation/dlinear/core",
        "33f079e4e1fb5555f4cc0e5ecc40abc73bd9ccbc0db6f55079e620106f6fe456",
    ),
}


def original():
    """Load the five reviewed implementation files only. No package setup or network."""
    with patch.dict(sys.modules):
        for key, (stem, h) in FILES.items():
            path = UPSTREAM / (stem + ".py")
            if sha256(path.read_bytes()).hexdigest() != h:
                raise ValueError(f"Unexpected upstream module {path}")
            name = "_fresh_demand." + key
            spec = importlib.util.spec_from_file_location(name, path)
            module = importlib.util.module_from_spec(spec)
            if key == "nn.modules.saits":
                module.__package__ = name  # loss.py normally sits inside this package.
            sys.modules[name] = module
            spec.loader.exec_module(module)
        return module._DLinear(
            n_steps=480,
            n_features=6,
            moving_avg_window_size=17,
            individual=False,
            d_model=64,
        )


def context(history, root=retail.ROOT):
    """Training-period covariates only, in the same pair and date order as stock_history."""
    p = root / "train.parquet"
    retail.verify(p, "train")
    fields = ["discount", "holiday_flag", "precpt", "avg_temperature"]
    frame = pd.read_parquet(
        p, columns=["store_id", "product_id", "dt", *fields]
    ).sort_values(["store_id", "product_id", "dt"])
    if (
        tuple(map(tuple, frame[["store_id", "product_id"]].to_numpy()[::90].tolist()))
        != history.train.pairs
    ):
        raise ValueError("Unexpected pair order")
    cov = frame[fields].to_numpy(dtype=np.float32).reshape(-1, 30, 4)
    if not np.isfinite(cov).all():
        raise ValueError("Unexpected missing history feature")
    return cov / (cov.max(axis=1, keepdims=True) + 0.1)


def tensor(hourly, missing, cov):
    """Authors' 30-day, 16-hour, six-channel input. Zero-fill masked sales only."""
    shape = (len(hourly), 30, 16, 6)
    x = np.empty(shape, np.float32)
    x[:, :, :, 0] = np.where(missing, 0, hourly)
    x[:, :, :, 1:5] = cov[:, :, None, :]
    x[:, :, :, 5] = np.arange(16) / 15
    valid = np.ones(shape, np.float32)
    valid[:, :, :, 0] = ~missing
    return x.reshape(-1, 480, 6), valid.reshape(-1, 480, 6)


def evaluate_channel(x, valid, params):
    """Compute just sales. The feature projection commutes with the time map up to biases."""

    def ma(z):
        padded = np.pad(z, ((0, 0), (8, 8), (0, 0)), mode="edge")
        return (sum(padded[:, i : i + 480] for i in range(17)) / 17).astype(np.float32)

    trend = ma(x)
    out = np.zeros(x.shape[:2], np.float32)
    for name, piece in (("seasonal", x - trend), ("trend", trend)):
        emb = f"linear_{name}_embedding."
        final = f"linear_{name}_output."
        time = f"backbone.linear_{name}."
        weights = params[final + "weight"][0]
        u = weights @ params[emb + "weight"]
        z = piece @ u[:6] + valid @ u[6:] + weights @ params[emb + "bias"]
        out += z @ params[time + "weight"].T + (
            weights.sum() * params[time + "bias"] + params[final + "bias"][0]
        )
    return np.maximum(out, 0)


def recover(history, missing, cov, params):
    """Restore marked hours, including partially sold hours, using the published zero floor."""
    hourly = history.hourly
    if (
        missing.shape != hourly.shape
        or missing.dtype != bool
        or hourly.shape[1:] != (90, 16)
    ):
        raise ValueError("Expected 90 observed days and aligned stock masks")
    raw = hourly.reshape(-1, 30, 16)
    masks = missing.reshape(-1, 30, 16)
    daily = history.train.sales.astype(float, copy=True).reshape(-1, 30)
    for start in range(0, len(raw), 512):
        sl = slice(start, start + 512)
        x, m = tensor(raw[sl], masks[sl], cov[sl])
        estimates = evaluate_channel(x, m, params).reshape(-1, 30, 16)
        daily[sl] += np.where(masks[sl], estimates - raw[sl], 0).sum(axis=2)
    if not np.isfinite(daily).all() or daily.min() < -1e-5:
        raise ValueError("Bad daily demand")
    return np.maximum(daily, 0).reshape(-1, 90)


def fit(history, cov):
    """Share one imputer with no privileged stock flags. No keeper or evaluation data."""
    import torch

    torch.manual_seed(1024)
    torch.set_num_threads(4)
    model = original()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.001, weight_decay=1e-5)
    hourly = history.hourly
    x, valid = tensor(
        hourly.reshape(-1, 30, 16),
        retail.infer_stockouts(hourly).reshape(-1, 30, 16),
        cov,
    )
    x, valid = torch.from_numpy(x), torch.from_numpy(valid)
    for epoch in range(5):
        losses = []
        for ids in torch.randperm(len(x)).split(128):
            y = x[ids]
            observed = valid[ids]
            hide = torch.zeros_like(y)
            hide[:, :, 0] = (torch.rand(y.shape[:2]) < 0.2) * observed[:, :, 0]
            m = observed - hide
            inputs = {
                "X": y * m,
                "missing_mask": m,
                "X_ori": y,
                "indicating_mask": hide,
                "norm_val": 1.0,
            }
            optimizer.zero_grad(set_to_none=True)
            loss = model(inputs)["loss"]
            loss.backward()
            optimizer.step()
            losses.append(loss.item())
        print(epoch + 1, float(np.mean(losses)), flush=True)
    params = {k: t.detach().numpy() for k, t in model.state_dict().items()}
    # Guard the algebraic optimization against the original forward pass on missing cells.
    with torch.no_grad():
        batch = x[:256]
        m = valid[:256]
        original_values = (
            model({"X": batch, "missing_mask": m}, training=False)["imputed_data"][
                :, :, 0
            ]
            .clamp_min(0)
            .numpy()
        )
        replay = evaluate_channel(batch.numpy(), m.numpy(), params)
        use = m[:, :, 0].numpy() == 0
        print(
            "Maximum withheld-channel discrepancy",
            float(np.abs(original_values - replay)[use].max()),
        )
        np.testing.assert_allclose(
            original_values[use], replay[use], rtol=0.0001, atol=0.00005
        )
    return params


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path, help="A new file for the fitted matrices")
    args = p.parse_args()
    h, _ = retail.stock_history()
    params = fit(h, context(h))
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("xb") as file:
        np.savez_compressed(file, **params)
