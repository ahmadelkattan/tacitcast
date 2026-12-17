"""Reproduce the registered comparison and check every marked numerical exhibit."""

import argparse
from pathlib import Path

import numpy as np
from scipy.stats import binomtest, ttest_rel

from evaluator.development import DEV_SEEDS
from evaluator.measure import CORE, METHODS, ORACLE, SAID, validate
from evaluator.statistics import dm, mcs

# PW2b and PW2c, as released. The third attempt is evaluator.value and docs/headroom.md.
DOC = Path(__file__).resolve().parents[1] / "docs" / "headroom-pw2c.md"
TOUR = DEV_SEEDS[0]


def table(columns, rows):
    def line(values):
        return "| " + " | ".join(map(str, values)) + " |"

    return "\n".join(
        [line(columns), line(["---"] + ["---:"] * (len(columns) - 1)), *map(line, rows)]
    )


def money(x):
    return f"{x:,.0f}"


def window_errors(rows):
    by_seed = rows.groupby(["seed", "method", "window"])[["ae", "cells", "scaled", "valid"]].sum()
    if (by_seed.valid == 0).any():
        raise ValueError("A phase has no defined scale")
    by_seed["MAE"] = by_seed.ae / by_seed.cells
    by_seed["MASE"] = by_seed.scaled / by_seed.valid
    return by_seed.groupby(["method", "window"]).mean()


def decision(cost, errors, probes):
    """Eligibility is checked during measurement and in the paired injection tests."""
    difference = cost.Planner - cost[SAID]
    pct = difference.mean() / cost.Planner.mean()
    test = ttest_rel(cost.Planner, cost[SAID])
    interval = test.confidence_interval()
    passed = pct >= 0.01 and test.pvalue < 0.05
    labels = ["pass" if passed else "fail"]
    for phase in ("event", "after"):
        better = errors.loc[(SAID, phase), "MASE"] < errors.loc[("Calendar", phase), "MASE"]
        labels.append("pass" if better else "fail")
    clean = probes[["admitted", "release_change", "forecast_change"]].eq(0).all().all()
    labels.append("pass" if clean else "fail")
    adaptive = ttest_rel(cost.Adaptive, cost[SAID])
    ci = adaptive.confidence_interval()
    sign = binomtest(int((difference > 0).sum()), max(1, int((difference != 0).sum())))
    return "\n\n".join(
        [
            (
                f"**{'MET' if all(x == 'pass' for x in labels) else 'NOT MET'}** · "
                f"Cost {labels[0]} · During {labels[1]} · After {labels[2]} · Specificity {labels[3]}."
            ),
            (
                f"Perfect as said cost **{money(cost[SAID].mean())}** against Planner's "
                f"**{money(cost.Planner.mean())}**. The mean paired saving was **{money(difference.mean())} "
                f"({pct:.2%})** across {len(cost)} draws, with {int((difference > 0).sum())} wins. "
                f"The 95% paired interval was {money(interval.low)} to {money(interval.high)} "
                f"(t = {test.statistic:.2f}, two-sided p = {test.pvalue:.4f}). "
                f"The practical threshold was {money(0.01 * cost.Planner.mean())} (1%)."
            ),
            (
                f"Exploratory checks give a two-sided sign-test p of {sign.pvalue:.3f} against Planner. "
                f"Against Adaptive the paired saving was {money((cost.Adaptive - cost[SAID]).mean())} "
                f"(95% interval {money(ci.low)} to {money(ci.high)}, p = {adaptive.pvalue:.3f})."
            ),
        ]
    )


def annual_table(plans, cost):
    totals = (
        plans.groupby(["seed", "method"])[["short", "left", "monday_cost"]]
        .sum()
        .groupby("method")
        .mean()
    )
    rows = []
    for name in (*CORE, "Delayed", "Without South"):
        r = plans[plans.method == name]
        t = totals.loc[name]
        rows.append(
            [
                name,
                money(t.short),
                money(t.left),
                money(cost[name].mean()),
                money(t.monday_cost),
                f"{r.coverage.mean():.1%}",
                f"{r.event_interval.sum() / r.event_cells.sum():.1%}",
                r.binding.sum(),
                r.recapped.sum(),
                r.withdrawals.sum(),
            ]
        )
    return table(
        [
            "Policy",
            "Short",
            "Left",
            "Total",
            "Monday only",
            "80% cover",
            "Event cover",
            "Binding",
            "Recapped",
            "Withdrawals",
        ],
        rows,
    )


def seed_table(plans):
    annual = plans.groupby(["seed", "method"]).cost.sum().unstack()
    peaks = plans.groupby("seed").peak.first()
    return table(
        ["Seed", "South peak", *CORE, "Planner − as said"],
        [
            [
                f"{i} (tour)" if i == TOUR else i,
                f"{peaks[i]:.1%}",
                *[money(r[k]) for k in CORE],
                money(r.Planner - r[SAID]),
            ]
            for i, r in annual.iterrows()
        ],
    )


def event_table(effects, group):
    rows = effects[effects.group == group]
    values = rows.groupby(["seed", "id", "method"])[["ae", "cells", "cost", "saved"]].sum()
    values["mae"] = values.ae / values.cells
    values = values.unstack()
    panel = values.drop(TOUR, level="seed")
    tour = values.loc[TOUR]
    matrix = []
    for key in tour.index:
        sample = panel.xs(key, level="id")
        row = [key, *[f"{sample.mae[method].mean():.3f}" for method in ("Calendar", SAID, ORACLE)]]
        for method in (SAID, ORACLE):
            saved = sample.saved[method]
            row.extend(
                [
                    f"{saved.mean():,.1f}",
                    f"{(saved > 0).sum()}/{(saved < 0).sum()}",
                    f"{tour.saved.loc[key, method]:,.1f}",
                ]
            )
        matrix.append(row)
    return table(
        [
            "Event" if group == "event" else "Type",
            "Calendar MAE",
            "Said MAE",
            "Oracle MAE",
            "Said saved",
            "W/L",
            "Tour said",
            "Oracle saved",
            "W/L",
            "Tour oracle",
        ],
        matrix,
    )


def by_phase(effects):
    rows = effects[(effects.group == "event") & (effects.seed != TOUR)]
    totals = rows.groupby(["seed", "id", "method", "phase"])[["ae", "cells"]].sum()
    rates = (totals.ae / totals.cells).groupby(["id", "method", "phase"]).mean()
    return table(
        ["Event", "During Calendar", "Said", "Oracle", "After Calendar", "Said", "Oracle"],
        [
            [
                key,
                *[
                    f"{rates[key, name, phase]:.3f}" if (key, name, phase) in rates else "—"
                    for phase in ("event", "after")
                    for name in ("Calendar", SAID, ORACLE)
                ],
            ]
            for key in sorted(rows.id.unique())
        ],
    )


def accuracy_table(accuracy, cost):
    a = accuracy.groupby(["method", "level"])[["mae", "bias", "mase"]].mean()
    return table(
        ["Method", "Cost", "Store MAE", "Bias", "MASE", "Depot MAE", "Bias", "MASE"],
        [
            [
                name,
                money(cost[name].mean()),
                *[f"{x:.4f}" for level in ("Store", "Depot") for x in a.loc[(name, level)]],
            ]
            for name in METHODS
        ],
    )


def window_table(errors):
    rows = []
    for name in METHODS:
        rows.append(
            [
                name,
                *[
                    f"{errors.loc[(name, phase), field]:.4f}"
                    for phase in ("event", "after")
                    for field in ("MASE", "MAE")
                ],
            ]
        )
    counts = errors.loc["Calendar"]
    return table(["Policy", "During MASE", "During MAE", "After MASE", "After MAE"], rows) + (
        f"\n\nPer draw on average, {counts.loc['event', 'valid']:,.1f} of "
        f"{counts.loc['event', 'cells']:,.1f} affected cells and "
        f"{counts.loc['after', 'valid']:,.1f} of {counts.loc['after', 'cells']:,.1f} "
        "post-event cells had a usable scale."
    )


def control_table(controls):
    grouped = controls.groupby(["id", "method"])
    values = grouped[["target", "dispatch"]].sum().unstack()
    counts = grouped.size().unstack()
    return table(
        [
            "Incident",
            "Seed-weeks",
            "Said forecast",
            "Said release",
            "Oracle forecast",
            "Oracle release",
        ],
        [
            [
                key,
                counts.loc[key, SAID],
                *[
                    r[field, method]
                    for method in (SAID, ORACLE)
                    for field in ("target", "dispatch")
                ],
            ]
            for key, r in values.iterrows()
        ],
    )


def physical(plans, cost):
    totals = plans.groupby(["seed", "method"])[
        ["demand", "delivered", "lost", "historical", "first_day"]
    ].sum()
    a = totals.groupby("method").mean()
    transitions = plans[(plans.method == SAID) & (plans.date != plans.date.max())]
    gap = transitions.groupby("seed").gap.sum().mean()
    demand = a.loc[SAID, "demand"]
    return (
        f"The average year had {money(a.loc[SAID, 'demand'])} cases requested. "
        f"As said delivered {money(a.loc[SAID, 'delivered'])} from Central to depots. "
        f"Depot losses averaged {money(a.loc[SAID, 'lost'])} cases against "
        f"{money(a.loc['Planner', 'lost'])} for Planner and {money(a.loc[SAID, 'historical'])} "
        f"under the original same-day historical policy. Fill rates were "
        f"{1 - a.loc[SAID, 'lost'] / demand:.2%}, {1 - a.loc['Planner', 'lost'] / demand:.2%} "
        f"and {1 - a.loc[SAID, 'historical'] / demand:.2%} respectively. "
        f"Mondays accounted for {a.loc[SAID, 'first_day'] / a.loc[SAID, 'delivered']:.1%} "
        f"of as-said releases. Summed across 51 resets, historical depots held "
        f"{money(gap)} more cases than the as-said closing stocks. "
        f"A no-report rule carrying forward zero orders after a completely silent store-week "
        f"cost {money(cost['Silent shop'].mean())}."
    )


def concentration(effects, exposure, cost):
    totals = exposure.sum()
    south = effects[(effects.group == "event") & (effects.id == "south") & (effects.method == SAID)]
    savings = south.groupby(["seed", "phase"]).saved.sum().unstack().mean()
    overall = (cost["Without South"] - cost[SAID]).mean()
    return (
        f"Removing the South shock from the generator under the same noise identifies "
        f"{totals.added:,} incremental cases. Chains account for {totals.chains / totals.added:.1%}. "
        f"Only {totals.omitted / totals.added:.1%} fall outside the initial report. "
        f"In the scoped omission, as said saved {money(savings['event'])} during the event and "
        f"{'cost' if savings['after'] < 0 else 'saved'} {money(abs(savings['after']))} "
        f"{'more ' if savings['after'] < 0 else ''}afterward. The full-year, all-depot saving from including "
        f"South was {money(overall)}. Later weeks and out-of-scope cells contributed "
        f"{money(overall - savings.sum())} beyond the scoped result."
    )


def false_report(plans, cost):
    injected = plans[plans.method == "Unverified"]
    moved = injected[injected.release_change > 0]
    extra = cost.Unverified - cost[SAID]
    return (
        f"Treating the mistaken S05 report as a genuine conversation changed forecasts on "
        f"{injected.loc[injected.forecast_change > 0, 'seed'].nunique()} of 16 draws and releases "
        f"in {len(moved)} seed-weeks ({moved.release_change.sum():,} cases in absolute changes). "
        f"Annual cost rose on {(extra > 0).sum()} draws and fell on {(extra < 0).sum()}. "
        f"The mean cost change was {extra.mean():+,.2f}."
    )


def sensitivity(plans, cost):
    peaks = plans.groupby("seed").peak.first()
    rows = []
    for label, group in [
        ("Below 23%", cost[peaks < 0.23]),
        ("At least 23%", cost[peaks >= 0.23]),
        ("All", cost),
    ]:
        rows.append(
            [
                label,
                len(group),
                money((group.Planner - group[SAID]).mean()),
                money((group.Planner - group[ORACLE]).mean()),
                money((group[SAID] - group[ORACLE]).mean()),
                int((group[SAID] < group[ORACLE]).sum()),
            ]
        )
    weekly = plans.groupby(["date", "method"]).cost.mean().unstack()
    top = (weekly.Planner - weekly[SAID]).nlargest(2)
    return table(
        [
            "South peak",
            "Draws",
            "Planner − said",
            "Planner − oracle",
            "Said − oracle",
            "Said beats oracle",
        ],
        rows,
    ) + (
        f"\n\nThe two strongest weeks for as said against Planner were {top.index[0]} and {top.index[1]} "
        f"(target Mondays). Together they saved {money(top.sum())} on average, "
        f"{top.sum() / (cost.Planner - cost[SAID]).mean():.1%} of the annual difference."
    )


def inference(accuracy, plans):
    rows, sets = [], []

    def compare(metric, values, a, b):
        stat, p = dm(values[a], values[b])
        rows.append(
            [metric, a, b, f"{stat:.2f}", f"{p:.4g}", f"{dm(values[a], values[b], 3)[1]:.4g}"]
        )

    for level in ("Store", "Depot"):
        wide = (
            accuracy[accuracy.level == level]
            .groupby(["date", "method"])
            .mase.mean()
            .unstack()
            .dropna()
        )
        simple = [method for method in METHODS if method not in ("Issued", "Planner", SAID, ORACLE)]
        for method in [*simple, "Planner", SAID, ORACLE]:
            if method != "Calendar":
                compare(f"{level} MASE", wide, "Calendar", method)
        compare(f"{level} MASE", wide, "Adaptive", SAID)
        for block in (4, 8):
            groups = [simple, [*simple, "Planner", SAID, ORACLE]]
            sets.append(
                [
                    level,
                    len(wide),
                    block,
                    *[", ".join(mcs({k: wide[k] for k in group}, block=block)) for group in groups],
                ]
            )
    weekly = plans.groupby(["date", "method"]).cost.mean().unstack()
    for name in ("Calendar", "Issued", "Planner", "Adaptive"):
        compare("Cost", weekly, name, SAID)
    return (
        table(["Loss", "A", "B", "DM", "p", "p (3 lags)"], rows),
        table(["Series", "Weeks", "Block", "Without facts", "Including reports"], sets),
    )


def exhibits(data):
    validate(data)
    panel = {k: v[v.seed != TOUR] for k, v in data.items()}
    plans = panel["plans"]
    cost = plans.groupby(["seed", "method"]).cost.sum().unstack()
    errors = window_errors(panel["windows"])
    tests, sets = inference(panel["accuracy"], plans)
    return {
        "decision": decision(cost, errors, plans[plans.method == "Rejected"]),
        "annual": annual_table(plans, cost),
        "windows": window_table(errors),
        "phases": by_phase(data["effects"]),
        "events": event_table(data["effects"], "event"),
        "types": event_table(data["effects"], "type"),
        "sensitivity": sensitivity(plans, cost),
        "seeds": seed_table(data["plans"]),
        "accuracy": accuracy_table(panel["accuracy"], cost),
        "dm": tests,
        "mcs": sets,
        "physical": physical(plans, cost),
        "concentration": concentration(panel["effects"], panel["exposure"], cost),
        "false": false_report(plans, cost),
        "controls": control_table(panel["controls"]),
    }


def chart(plans):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import StrMethodFormatter

    annual = plans.groupby(["seed", "method"]).cost.sum().unstack().drop(TOUR)
    delta = annual.Planner - annual[SAID]
    goal = 0.01 * annual.Planner.mean()
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.set_axisbelow(True)
    ax.grid(axis="x", color="#e2e8ec")
    ax.axvline(0, color="#495760", lw=1)
    ax.axvline(goal, color="#aa6229", ls="--", label="1% of mean Planner cost")
    ax.axvline(delta.mean(), color="#006865", label="Mean saving")
    ax.scatter(delta, np.arange(len(delta)), color=np.where(delta < 0, "#ae4331", "#006865"), s=33)
    ax.set_yticks(range(len(delta)), labels=delta.index, fontsize=8)
    ax.invert_yaxis()
    ax.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    ax.set_xlabel("Annual Planner cost minus Perfect as said, simulated units")
    ax.set_title(
        "The average saving misses the practical threshold", loc="left", weight="bold", pad=14
    )
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=5)
    ax.legend(frameon=False, loc="upper right", fontsize=9)
    fig.tight_layout()
    fig.savefig(DOC.parent / "charts" / "headroom.png", dpi=160)
    plt.close(fig)


def update(data, write=False, *, diagnostics=None):
    from evaluator.decision_report import exhibits as continuous

    page = DOC.read_text()
    original = page
    blocks = exhibits(data)
    if diagnostics is not None:
        blocks.update(continuous(data, diagnostics))
    for name, value in blocks.items():
        start, end = f"<!-- {name} -->", f"<!-- /{name} -->"
        if page.count(start) != 1 or page.count(end) != 1:
            raise ValueError(f"Missing or duplicate exhibit {name}")
        i, j = page.index(start) + len(start), page.index(end)
        page = page[:i] + "\n" + value + "\n" + page[j:]
    if write:
        DOC.write_text(page)
        chart(data["plans"])
    elif page != original:
        raise SystemExit("Exhibits differ from replay. Check the change before refreshing.")
    if diagnostics is not None:
        print(blocks["selection"])
        print("\nPW2b")
    print(exhibits_summary(page))


def exhibits_summary(page):
    return page.split("<!-- decision -->")[1].split("<!-- /decision -->")[0].strip()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Refresh numerical tables and chart")
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    from evaluator import absorption, replenishment

    diagnostic = absorption.run(args.workers)
    update(replenishment.run(args.workers), args.write, diagnostics=diagnostic)
