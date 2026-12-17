"""Checked exhibits for the four decisions. All tests pair complete company years."""

from scipy.stats import ttest_rel

from evaluator.absorption import SWITCHES, summary
from evaluator.headroom import TOUR, money, table, window_errors
from evaluator.measure import METHODS, ORACLE, SAID
from evaluator.replenishment import JOBS, NIGHT, RETURN, STRESSES, check
from evaluator.statistics import dm


def switches(rows):
    x = summary(rows)
    out = [[key, *(f"{v:,.1f}" for v in x.loc[key])] for key in x.index]
    out.insert(2, ["Year %", *(f"{v:.2%}" for v in x.loc["Year"] / x.loc["Comparator"])])
    return table(["Scope", *SWITCHES], out)


def gate(cost, errors, probes):
    """Specificity also requires exact physical equality in Study.close."""
    stats = ttest_rel(cost.Planner, cost[SAID])
    passed = (
        cost.Planner - cost[SAID]
    ).mean() >= 0.01 * cost.Planner.mean() and stats.pvalue < 0.05
    accuracy = [
        errors.loc[(SAID, phase), "MASE"] < errors.loc[("Calendar", phase), "MASE"]
        for phase in ("event", "after")
    ]
    clean = probes[["admitted", "release_change", "forecast_change"]].eq(0).all().all()
    return [passed, *accuracy, clean]


def paired(annual, ops):
    comparisons, tour = [], []
    for job in JOBS:
        costs = annual.loc[job].drop(TOUR)
        example = annual.loc[job].loc[TOUR]
        week = ops.loc[ops.job == job].groupby(["date", "method"]).cost.mean().unstack()
        for base in ("Planner", "Adaptive"):
            for name, short in ((SAID, "Said"), (ORACLE, "Oracle")):
                gain = costs[base] - costs[name]
                test = ttest_rel(costs[base], costs[name])
                ci = test.confidence_interval()
                comparisons.append(
                    [
                        job,
                        base,
                        short,
                        f"{gain.mean():+,.2f}",
                        f"{gain.mean() / costs[base].mean():+.3%}",
                        f"[{ci.low:,.1f}, {ci.high:,.1f}]",
                        int((gain > 0).sum()),
                        f"{test.pvalue:.3g}",
                        *[f"{dm(week[base], week[name], lag)[1]:.3g}" for lag in (0, 3)],
                    ]
                )
                tour.append(
                    [
                        job,
                        base,
                        short,
                        money(example[base]),
                        money(example[name]),
                        f"{1 - example[name] / example[base]:+.3%}",
                    ]
                )
    return {
        "paired": table(
            [
                "Job",
                "Against",
                "Report",
                "Saved",
                "%",
                "95% CI",
                "Wins",
                "Paired p",
                "DM p",
                "DM p(3)",
            ],
            comparisons,
        ),
        "example": table(["Job", "Against", "Report", "Base", "Cost", "Saved"], tour),
    }


def development_probes(plans):
    return plans[(plans.method == "Rejected") & (plans.seed != TOUR)]


def admissions(data, annual):
    window = data["windows"]
    errors = window_errors(window[window.seed != TOUR])
    probes = development_probes(data["plans"])
    rows = []
    winners = []
    for job in JOBS:
        x = annual.loc[job].drop(TOUR)
        results = gate(x, errors, probes)
        if all(results):
            winners.append(job)
        rows.append(
            [
                job,
                *(money(x[k].mean()) for k in ("Planner", "Adaptive", SAID, ORACLE)),
                *("pass" if ok else "fail" for ok in results),
            ]
        )
    choice = winners[0] if winners else JOBS[0]
    return (
        table(
            [
                "Job",
                "Planner",
                "Adaptive",
                "As said",
                "Oracle",
                "Cost",
                "During",
                "After",
                "Specificity",
            ],
            rows,
        )
        + f"\n\n**{choice}** "
        + ("passes." if winners else "is the realism fallback. No candidate passes.")
    )


def sensitivity(data, ops, annual):
    peaks = data["plans"].groupby("seed").peak.first().drop(TOUR)
    stress = data["stress"].query("seed != @TOUR").groupby(["job", "variant"])[
        ["planner", "said"]
    ].sum() / len(peaks)
    rows, concentration = [], []
    for job in JOBS:
        costs = annual.loc[job].drop(TOUR)
        row = [job]
        for mask in (peaks < 0.23, peaks >= 0.23):
            row.append(money((costs.Planner - costs[SAID])[mask].mean()))
        row.extend(
            money((costs.Planner - costs[m]).mean()) for m in ("Delayed", "Without South", "Late")
        )
        row.append(f"{(costs[SAID] - costs[ORACLE]).mean():+,.2f}")
        for label in STRESSES:
            stressrow = stress.loc[job, label]
            row.append(f"{money(stressrow.planner)} / {stressrow.planner - stressrow.said:+,.1f}")
        rows.append(row)
        weekly = ops[ops.job == job].groupby(["date", "method"]).cost.mean().unstack()
        delta = weekly.Planner - weekly[SAID]
        top = delta.nlargest(2)
        concentration.append(
            [job, *top.index, f"{top.sum():+,.2f}", f"{delta.drop(top.index).sum():+,.2f}"]
        )
    van = ops[ops.job == "Van"]
    net = (van.cost - RETURN * van.returns).groupby(van.method).sum() / len(peaks)
    return (
        table(
            ["Job", "<23%", "≥23%", "Delayed", "No South", "Late", "Said − oracle", *STRESSES], rows
        )
        + f"\n\nWithout return handling, Van Planner costs {money(net.Planner)} and as said {money(net[SAID])}."
        + "\n\n"
        + table(["Job", "Best Monday", "Second", "Combined", "Other 50"], concentration)
    )


def physical(ops):
    annual = ops.groupby(["job", "seed", "method"])
    values = annual[["lost", "waste", "central", "nights", "returns", "sent"]].sum()
    values["closing"] = annual.closing.last()
    means = values.groupby(["job", "method"]).mean()
    return table(
        [
            "Job",
            "Policy",
            "Shipped",
            "Missed",
            "Write-offs",
            "Of which Central",
            "Holding cost",
            "Return cost",
            "Year-end cases",
        ],
        [
            [
                job,
                name,
                *map(
                    money,
                    (
                        r.sent,
                        r.lost,
                        r.waste,
                        r.central,
                        r.nights * NIGHT,
                        r.returns * RETURN,
                        r.closing,
                    ),
                ),
            ]
            for job in JOBS
            for name in ("Planner", SAID, ORACLE, "Adaptive", "Adjusted 4")
            for r in (means.loc[(job, name)],)
        ],
    )


def values(frame, job, group):
    rows = frame[(frame.job == job) & (frame.group == group)]
    annual = rows.groupby(["seed", "id", "method"])[["saved", "system"]].sum().unstack()
    body = []
    for key in sorted(rows.id.unique()):
        data = annual.xs(key, level="id")
        sample = data.drop(TOUR)
        line = [key]
        for name in (SAID, ORACLE):
            for field in ("saved", "system"):
                s = sample[field, name]
                line.extend([f"{s.mean():+,.2f}", f"{(s > 0).sum()}/{(s < 0).sum()}"])
            line.append(f"{data.loc[TOUR, ('saved', name)]:+,.2f}")
        body.append(line)
    return table(
        [
            group.title(),
            "Said local",
            "W/L",
            "Annual",
            "W/L",
            "Tour local",
            "Oracle local",
            "W/L",
            "Annual",
            "W/L",
            "Tour local",
        ],
        body,
    )


def indirect(data):
    grouped = data.groupby(["id", "method", "job"])
    counts = grouped.size()
    sums = grouped[["target", "dispatch"]].sum()
    return table(
        ["Window", "N", "Forecast", *JOBS],
        [
            [
                item,
                counts.loc[(item, SAID, "Daily")],
                *[
                    f"{sums.loc[(item, SAID, j), field]}/{sums.loc[(item, ORACLE, j), field]}"
                    for j, field in [("Daily", "target"), *((j, "dispatch") for j in JOBS)]
                ],
            ]
            for item in sorted(data.id.unique())
        ],
    )


def exhibits(data, diagnostics):
    check(data)
    ops = data["operations"]
    annual = ops.groupby(["job", "seed", "method"]).cost.sum().unstack()
    sample = ops[ops.seed != TOUR]
    means = sample.groupby(["job", "method"]).cost.sum() / 16
    levels = [
        [job, i, *(f"{r[k]:,.2f}" for k in ("Planner", "Adaptive", SAID, ORACLE))]
        for job in JOBS
        for i, r in annual.loc[job].iterrows()
    ]
    draws = []
    for i in sorted(sample.seed.unique()):
        c = annual.xs(i, level="seed")
        draws.append(
            [
                str(i),
                *[
                    f"{c.loc[k, 'Planner'] - c.loc[k, name]:+,.1f}"
                    for k in JOBS
                    for name in (SAID, ORACLE)
                ],
            ]
        )
    return {
        "south-split": south_table(data["omissions"]),
        "clock": clock_table(data["stress"], sample),
        "levels": table(["Job", "Year", "Planner", "Adaptive", "Said", "Oracle"], levels),
        "selection": admissions(data, annual),
        "switches": switches(diagnostics),
        **paired(annual, sample),
        "alternatives": table(
            ["Method", *JOBS], [[name, *[money(means[j, name]) for j in JOBS]] for name in METHODS]
        ),
        "inventory": physical(sample),
        "draws": table(["Draw", *[f"{j} {v}" for j in JOBS for v in ("said", "oracle")]], draws),
        "stress": sensitivity(data, sample, annual),
        "movement": indirect(data["movement"].query("seed!=@TOUR")),
        **{
            f"{job}-{group}": values(data["omissions"], job, group)
            for job in JOBS
            for group in ("event", "type")
        },
    }


def south_table(frame):
    rows = frame[(frame.job == "Daily") & (frame.method == SAID) & (frame.id == "south")]
    out = []
    for label, part in (
        ("Development", rows[rows.seed != TOUR]),
        ("Tour", rows[rows.seed == TOUR]),
    ):
        n = part.seed.nunique()
        active = part[part.active]
        local = active.saved.sum() / n
        system = active.system.sum() / n
        whole = part.system.sum() / n
        out.append(
            [label, *[f"{a:+,.2f}" for a in (local, system - local, system, whole - system, whole)]]
        )
    return table(
        ["South", "Local window", "Rest of network", "System window", "Other weeks", "Annual"], out
    )


def clock_table(stress, sample):
    close = stress[stress.variant == "Close"]
    dev = close[close.seed != TOUR].groupby("job")[["planner", "said"]].sum() / 16
    tour = close[close.seed == TOUR].groupby("job")[["planner", "said"]].sum()
    clock = table(
        ["Output at close", "Planner", "Said", "Saved", "Tour Planner", "Tour said", "Tour saved"],
        [
            [
                job,
                *[
                    f"{v:,.2f}"
                    for d in (dev, tour)
                    for v in (d.planner[job], d.said[job], d.planner[job] - d.said[job])
                ],
            ]
            for job in JOBS
        ],
    )
    life = []
    for label, days in [("Five days", 5), ("Primary", 7), ("Fourteen days", 14)]:
        if days == 7:
            rows = sample[(sample.job == "Weekly") & (sample.method == "Planner")]
        else:
            rows = stress[
                (stress.seed != TOUR) & (stress.job == "Weekly") & (stress.variant == label)
            ]
        life.append(
            [days, *[money(rows[k].sum() / 16) for k in ("sent", "lost", "waste", "central")]]
        )
    return (
        clock
        + "\n\n"
        + table(
            ["Weekly Planner life", "Shipped", "Missed", "Write-offs", "Of which Central"], life
        )
    )
