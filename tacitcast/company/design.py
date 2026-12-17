"""One draw per company. The operational build and evaluator use identical settings."""

from datetime import date, timedelta
from pathlib import Path

import numpy as np
import yaml

from .catalog import SKUS

DEFAULT_SETTINGS = Path(__file__).resolve().parents[1] / "settings.yaml"
TOUR = 1731


def shift(start, days):
    return (date.fromisoformat(start) + timedelta(days=days)).isoformat()


def configuration(seed=None, settings=DEFAULT_SETTINGS):
    cfg = yaml.safe_load(Path(settings).read_text(encoding="utf-8"))
    cfg["seed"] = seed = cfg["seed"] if seed is None else seed
    central = seed == TOUR
    final = shift(cfg["start"], 7 * cfg["weeks"] - 1)
    for name, spec in (cfg["events"] | cfg["background"]).items():
        if "ranges" not in spec:
            continue
        rng = np.random.default_rng([seed, 200, *name.encode()])
        for key, (low, high) in spec["ranges"].items():
            if low > high:
                raise ValueError(f"{name}.{key} has reversed bounds")
            if key in {"offset", "days", "delay", "rebound_days"}:
                spec[key] = (low + high) // 2 if central else int(rng.integers(low, high + 1))
            else:
                spec[key] = (low + high) / 2 if central else float(rng.uniform(low, high))
        spec["start"] = shift(spec["start"], spec.get("offset", 0))
        if spec.get("lasting"):
            spec["days"] = (date.fromisoformat(final) - date.fromisoformat(spec["start"])).days + 1
        for key in ("customers", "products"):
            choices = spec.get(key + "_options")
            if choices:
                spec[key] = choices[0 if central else int(rng.integers(len(choices)))]
        spec.setdefault("products", SKUS.copy())
        if name == "fridge" and not central and rng.random() < spec["no_recovery"]:
            spec["recovery"] = 0.0
        if name == "renovation":
            spec["slip"] = 7 if central else int(rng.choice(spec["slips"]))
            spec["days"] += spec["slip"]
    return cfg
