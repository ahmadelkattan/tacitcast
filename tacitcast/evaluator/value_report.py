"""Tables for PW2d, built from the frames evaluator.value returns.

One line decides: every report as people would say it against the comparator,
all three decisions, the 52 charged weeks, on the registered base. Every other
table is a reading of the same runs and carries no verdict.
"""

from itertools import combinations

import numpy as np
import pandas as pd
from scipy.stats import binomtest, nct, ttest_1samp, ttest_rel, wilcoxon
from scipy.stats import t as student

import supply
from evaluator.headroom import table
from evaluator.notice import EVENTS, clock
from evaluator.notice import table as notice_table
from evaluator.value import (
    APART,
    AROUND,
    BASE,
    CROSSED,
    DECISIONS,
    FACTORS,
    KNOWN,
    NONE,
    ORACLE,
    PANEL,
    PLANNER,
    RULES,
    SAID,
    TOUR,
    shapley,
)

BAR = 0.01
SCREEN = 0.001  # an answer worth less stays off the question screen
CANDIDATES = {
    "Company-wide": DECISIONS,
    "Depot targets only": ("depots",),
    "Plant schedule only": ("plant",),
    "Purchasing only": ("buyer",),
}
ROLE = {"depots": "Depot targets", "plant": "Plant schedule", "buyer": "Purchasing"}


def units(x):
    return f"{x:,.0f}"


def signed(x, digits=1):
    return f"{x:+,.{digits}f}"


def pick(paths, full, less=None, part=(), column="cost"):
    """One path's annual figure by development year."""
    less = full if less is None else less
    rows = paths[(paths.full == full) & (paths.less == less) & (paths.part == "+".join(part))]
    if rows.seed.duplicated().any() or rows.empty:
        raise ValueError(f"Missing or repeated path {full} / {less} / {part}")
    return rows.set_index("seed")[column].reindex(PANEL)


def paired(base, other, reference=None):
    """Saving of other against base over the development years, with the frozen test."""
    saving = base - other
    test = ttest_rel(base, other)
    low, high = test.confidence_interval()
    reference = base if reference is None else reference
    p = test.pvalue if np.isfinite(test.pvalue) else 1.0
    return {
        "saving": saving.mean(),
        "pct": saving.mean() / reference.mean(),
        "low": low if np.isfinite(low) else 0.0,
        "high": high if np.isfinite(high) else 0.0,
        "p": p,
        "wins": int((saving > 0).sum()),
        "losses": int((saving < 0).sum()),
        "base": base.mean(),
        "passes": bool(saving.mean() / reference.mean() >= BAR and p < 0.05),
    }


def of(part, whole):
    """A saving as a share of what knowing every order saves."""
    return "n/a" if whole <= 0 else f"{part / whole:+.0%}"


def line(label, r, known):
    return [
        label,
        signed(r["saving"]),
        f"{r['pct']:+.2%}",
        f"{signed(r['low'])} to {signed(r['high'])}",
        f"{r['p']:.3f}",
        f"{r['wins']}–{r['losses']}",
        of(r["saving"], known),
    ]


HEAD = [
    "Saving a year",
    "Of comparator cost",
    "95% interval",
    "p",
    "Years won–lost",
    "Of what knowing every order saves",
]


def _reach(paths, full, part):
    return pick(paths, full) if part == DECISIONS else pick(paths, full, PLANNER, part)


def candidates(paths):
    """Each candidate decision: which decisions the reports reach."""
    base = pick(paths, PLANNER)
    rows = []
    for label, part in CANDIDATES.items():
        known = paired(base, _reach(paths, KNOWN, part))["saving"]
        said = paired(base, _reach(paths, SAID, part))
        oracle = paired(base, _reach(paths, ORACLE, part))
        rows.append(
            [
                *line(label, said, known),
                f"{signed(oracle['saving'])} ({oracle['pct']:+.2%})",
                signed(known),
            ]
        )
    return table(
        ["Reports reach", *HEAD, "Perfect oracle saves", "Knowing every order saves"], rows
    )


def window_errors(accuracy):
    by_seed = accuracy[accuracy.seed != TOUR].groupby(["method", "seed"]).sum(numeric_only=True)
    frame = pd.DataFrame(
        {
            "All": by_seed.scaled / by_seed.valid,
            "During": by_seed.event_scaled / by_seed.event_valid,
            "After": by_seed.after_scaled / by_seed.after_valid,
            "Depot during": by_seed.event_depot / by_seed.event_depot_cases,
            "Depot after": by_seed.after_depot / by_seed.after_depot_cases,
        }
    )
    return frame.groupby("method").mean()


def decision(data):
    """The registered gates on the one deciding line."""
    paths = data["paths"]
    full = paired(pick(paths, PLANNER), pick(paths, SAID))
    oracle = paired(pick(paths, PLANNER), pick(paths, ORACLE))
    known = paired(pick(paths, PLANNER), pick(paths, KNOWN))
    errors = window_errors(data["accuracy"])
    phases = ("During", "After")
    literal = [errors.loc[SAID, w] < errors.loc["Calendar alone", w] for w in phases]
    strict = [errors.loc[SAID, w] < errors.loc[NONE, w] for w in phases]
    specific = data["specific"][data["specific"].seed != TOUR]
    clean = bool(specific[["admitted", "forecast", "plan"]].eq(0).all().all())
    during, after = literal[0] and strict[0], literal[1] and strict[1]
    gates = [full["passes"], during, after, clean]
    words = ["pass" if x else "fail" for x in gates]
    e = errors
    return "\n\n".join(
        [
            (
                f"**{'MET' if all(gates) else 'NOT MET'}** · Cost {words[0]} · During {words[1]} · "
                f"After {words[2]} · Specificity {words[3]}."
            ),
            (
                f"With every report as people would say it, the company cost "
                f"**{units(full['base'] - full['saving'])}** a year against the comparator's "
                f"**{units(full['base'])}**. The mean paired saving was "
                f"**{signed(full['saving'])} ({full['pct']:+.2%})** over {len(PANEL)} development years, "
                f"with {full['wins']} years won and {full['losses']} lost. The 95% paired interval was "
                f"{signed(full['low'])} to {signed(full['high'])} (two-sided p = {full['p']:.3f}). "
                f"The bar was {signed(BAR * full['base'])} (1%). Perfect dates and scopes saved "
                f"{signed(oracle['saving'])} ({oracle['pct']:+.2%}, p = {oracle['p']:.3f}). Knowing every "
                f"order in advance saved {signed(known['saving'])} ({known['pct']:+.2%}) at the same "
                f"buffers, so every report together reached {of(full['saving'], known['saving'])} of that."
            ),
            (
                f"One-week store error inside event scopes, during events: {e.loc[SAID, 'During']:.4f} "
                f"with every report, {e.loc[NONE, 'During']:.4f} for the same rule with none and "
                f"{e.loc['Calendar alone', 'During']:.4f} for the released Calendar rule. In the four "
                f"weeks after: {e.loc[SAID, 'After']:.4f}, {e.loc[NONE, 'After']:.4f} and "
                f"{e.loc['Calendar alone', 'After']:.4f}. Both comparisons must hold in a phase for it "
                f"to pass. The comparator, with Sela's two reports, scored "
                f"{e.loc[PLANNER, 'During']:.4f} and {e.loc[PLANNER, 'After']:.4f}."
            ),
            (
                f"The week's miss for each depot and product an event touches, as a share of its "
                f"cases: during events {e.loc[SAID, 'Depot during']:.2%} with every report, "
                f"{e.loc[PLANNER, 'Depot during']:.2%} for the comparator and "
                f"{e.loc[NONE, 'Depot during']:.2%} with none. After: {e.loc[SAID, 'Depot after']:.2%}, "
                f"{e.loc[PLANNER, 'Depot after']:.2%} and {e.loc[NONE, 'Depot after']:.2%}."
            ),
        ]
    )


PARTS = ("lost sales", "write-offs", "finished stock", "materials")


def year(paths):
    """Where a year's cost comes from, for the main arms."""
    rows = []
    for label, name in (
        ("Base, no reports", NONE),
        ("Comparator (Sela's two reports)", PLANNER),
        (SAID, SAID),
        (ORACLE, ORACLE),
        ("Every order known in advance", KNOWN),
    ):
        get = {c: pick(paths, name, column=c).mean() for c in paths.columns[4:]}
        rows.append(
            [
                label,
                f"{get['cost']:,.1f}",
                *(f"{get[c]:,.1f}" for c in PARTS),
                f"{get['lost chilled'] + get['lost ambient']:,.0f}",
                f"{get['waste']:,.0f}",
                f"{get['no materials']:,.0f}",
            ]
        )
    return table(
        [
            "Arm",
            "Year",
            "Lost sales",
            "Write-offs",
            "Financing finished stock",
            "Financing materials",
            "Cases lost",
            "Cases written off",
            "Cases held back for materials",
        ],
        rows,
    )


def _split_years(paths, full, less, column="cost"):
    """Each year's cost by which decisions read the fuller ledger."""
    cost = {}
    for r in range(len(DECISIONS) + 1):
        for part in combinations(DECISIONS, r):
            if part == ():
                cost[part] = pick(paths, less, column=column)
            elif part == DECISIONS:
                cost[part] = pick(paths, full, column=column)
            else:
                cost[part] = pick(paths, full, less, part, column)
    return cost


def _split(paths, full, less, column="cost"):
    """Mean cost by which decisions read the fuller ledger."""
    return {part: cost.mean() for part, cost in _split_years(paths, full, less, column).items()}


def interval(series):
    low, high = ttest_1samp(series, 0).confidence_interval()
    return f"{signed(low)} to {signed(high)}"


def shares(paths):
    """Each decision's Shapley share of a saving against the comparator, with its paired interval."""
    rows = []
    for label, full in (("Every report as said", SAID), (ORACLE, ORACLE), ("Every order known", KNOWN)):
        share = shapley(_split_years(paths, full, PLANNER))
        for d in DECISIONS:
            s = share[d]
            rows.append(
                [
                    label,
                    ROLE[d],
                    signed(s.mean()),
                    interval(s),
                    f"{int((s > 0).sum())}–{int((s < 0).sum())}",
                ]
            )
    return table(
        ["Against the comparator", "Decision", "Its share of the saving, a year", "95% interval", "Years won–lost"],
        rows,
    )


LABELS = {
    "lost sales": "Lost sales",
    "write-offs": "Write-offs",
    "finished stock": "Financing finished stock",
    "materials": "Financing materials",
}


def power(paths):
    """What the frozen test could have shown, and which parts of the cost moved in how many years."""
    base, said = pick(paths, PLANNER), pick(paths, SAID)
    saving = base - said
    n = len(saving)
    spread = saving.std(ddof=1)
    error = spread / np.sqrt(n)
    critical = student.ppf(0.975, n - 1)
    bar = BAR * base.mean()
    reach = 1 - nct.cdf(critical, n - 1, bar / error) + nct.cdf(-critical, n - 1, bar / error)
    low, high = student.interval(0.90, n - 1, saving.mean(), error)
    worst = saving.idxmin()
    change = {c: pick(paths, SAID, column=c) - pick(paths, PLANNER, column=c) for c in LABELS}
    change["financing"] = change["finished stock"] + change["materials"]
    rows = []
    for column, label in (*LABELS.items(), ("financing", "Financing, both together")):
        x = change[column]
        rows.append(
            [
                label,
                signed(x.mean()),
                interval(x),
                f"{int((x < 0).sum())}",
                signed(x[worst]),
                signed(x.drop(worst).mean()),
            ]
        )
    text = (
        f"The {n} paired differences have a standard deviation of {spread:.1f} and a standard error "
        f"of {error:.2f}. The smallest mean saving the frozen test could call significant is "
        f"{critical * error:.1f} a year, {critical * error / base.mean():.2%} of the comparator's cost. "
        f"The bar is {bar:.1f}. At a true saving equal to the bar the test's power is {reach:.2f}. "
        f"The 90% interval is {signed(low)} to {signed(high)}, so neither a saving of 1% nor a loss of "
        f"1% is excluded. The differences are far from normal, and a signed-rank test, which the plan "
        f"did not register, gives a two-sided p of {wilcoxon(saving).pvalue:.3f}. None of this carries "
        "a verdict."
    )
    return (
        text
        + "\n\n"
        + table(
            [
                "Part of the cost",
                "Change with every report, a year",
                "95% interval",
                f"Years it fell, of {n}",
                f"In {worst}",
                f"In the other {n - 1}, a year",
            ],
            rows,
        )
    )


WORDS = {
    "whether": "Is it happening? (the whole report)",
    "end": "When does it end?",
    "start": "When did it start?",
    "where": "Which shops?",
    "size": "How big? (the true size)",
}


def answers(paths, notice):
    """Each answer's worth across the three decisions, and whether it reaches the screen."""
    base = pick(paths, PLANNER)
    rows, screen, first = [], [], []
    dev = notice[notice.seed != TOUR]
    cases = dev.groupby("event").cases.mean()
    unseen = dev.groupby("event").onset_shown.apply(lambda x: int(x.isna().sum()))
    for e in EVENTS:
        for answer, question in WORDS.items():
            name = f"{e} · {answer}"
            if not ((paths.full == name) | (paths.less == name)).any():
                continue
            full, less = (name, SAID) if answer == "size" else (SAID, name)
            total = paired(pick(paths, less), pick(paths, full), base)
            share = shapley(_split(paths, full, less))
            on = total["pct"] >= SCREEN and total["low"] > 0
            if total["pct"] >= SCREEN and total["wins"] > len(PANEL) / 2:
                first.append(f"{e}, {question.lower()} ({total['pct']:+.2%}, {total['wins']} years)")
            rows.append(
                [
                    e,
                    question,
                    signed(total["saving"]),
                    f"{total['pct']:+.3%}",
                    *(signed(share[d]) for d in DECISIONS),
                    f"{signed(total['low'])} to {signed(total['high'])}",
                    "yes" if on else "no",
                ]
            )
            if on:
                screen.append(f"{e}, {question.lower()} ({total['pct']:+.2%})")
    note = (
        "On the screen: " + "; ".join(screen) + "."
        if screen
        else "No single answer reaches the screen."
    )
    head = [
        "Event",
        "Answer",
        "Worth a year",
        "Of comparator cost",
        *(ROLE[d] for d in DECISIONS),
        "95% interval",
        "On the screen",
    ]
    return (
        table(head, rows)
        + f"\n\n{note} An answer is on the screen if it is worth at least 0.1% of the comparator's "
        f"cost ({SCREEN * base.mean():.1f} a year) across the three decisions and its paired interval "
        f"stays above zero. The comparator costs {base.mean():,.1f} a year. South moves "
        f"{cases['south']:+,.0f} cases a year.\n\nThe plan first screened on the same 0.1% and on a "
        f"saving in more than half the years, with no interval. By that rule the screen would hold: "
        + "; ".join(first)
        + ".\n\nWithout a start, a report takes effect on the day the orders first show the event. "
        "Where they never show it, the report takes no effect and the row removes the whole report, "
        f"Sela's own word included. Years of {len(PANEL)} in which that happens: "
        + ", ".join(f"{e} {unseen[e]}" for e in EVENTS)
        + "."
    )


def seeds(data):
    paths, notice = data["paths"], data["notice"]
    south = notice[notice.event == "south"].set_index("seed")
    rows = []
    for seed in (TOUR, *PANEL):
        get = paths[(paths.seed == seed) & (paths.full == paths.less)].set_index("full")
        base, said, oracle, known = (get.loc[x, "cost"] for x in (PLANNER, SAID, ORACLE, KNOWN))
        rows.append(
            [
                seed,
                f"{base:,.1f}",
                signed(base - said),
                f"{(base - said) / base:+.2%}",
                signed(base - oracle),
                signed(base - known),
                f"{south.loc[seed, 'cases']:+,.0f}",
                f"{south.loc[seed, 'days']:.0f}",
            ]
        )
    base = pick(paths, PLANNER)
    saving = base - pick(paths, SAID)
    worst = saving.abs().idxmax()
    rest, cost = saving.drop(worst), base.drop(worst)
    low, high = ttest_1samp(rest, 0).confidence_interval()
    share = rest.mean() / cost.mean()
    wins, losses = int((saving > 0).sum()), int((saving < 0).sum())
    sign = binomtest(wins, wins + losses).pvalue
    note = (
        f"One year carries the mean. Leaving out {worst} ({signed(saving[worst])}), the other "
        f"{len(rest)} development years average {signed(rest.mean())} ({share:+.2%} of their "
        f"comparator's cost), with a 95% interval of {signed(low)} to {signed(high)}. That is "
        f"{'still under' if share < BAR else 'over'} the bar of 1%. The median year saves "
        f"{signed(saving.median())}, and the median of the yearly percentages is "
        f"{(saving / base).median():+.2%}. Every report cost less in "
        f"{wins} years and more in {losses} (two-sided sign test p = {sign:.3f}). The frozen test "
        "is on the mean, and these three figures carry no verdict."
    )
    return (
        table(
            [
                "Seed",
                "Comparator",
                "Saved as said",
                "Of comparator",
                "Saved by oracle",
                "Saved knowing every order",
                "South cases",
                "South days",
            ],
            rows,
        )
        + "\n\n"
        + note
    )


PHASES = (
    "Before South starts",
    "While South lasts",
    "The four weeks after",
    "Until South's days leave the 26-week level",
    "The rest of the year",
)


def _phased(frame, notice):
    """The development years' rows, each with the phase of the year its week falls in."""
    south = notice[notice.event == "south"].set_index("seed")
    f = frame[frame.seed != TOUR].copy()
    monday = pd.to_datetime(f.date)
    start = pd.to_datetime(f.seed.map(south.start))
    end = start + pd.to_timedelta(f.seed.map(south.days) - 1, unit="D")
    day = pd.Timedelta(days=1)
    # A close reads the 182 days before it. South's last day is among them until 182 days on.
    f["phase"] = np.select(
        [
            monday + 6 * day < start,
            monday <= end,
            monday <= end + 28 * day,
            monday <= end + 182 * day,
        ],
        PHASES[:4],
        PHASES[4],
    )
    return f


def level(frame, notice):
    """The company forecast against orders by phase of the year, one week and five weeks ahead."""
    f = _phased(frame, notice)
    names = (NONE, PLANNER, SAID)
    rows = []
    for name in (*PHASES, "The whole year"):
        part = f if name == "The whole year" else f[f.phase == name]
        by = part.groupby(["method", "seed"])[["orders", "one", "five"]].sum()
        over = {h: (by[h] / by.orders - 1).unstack(0).reindex(PANEL) for h in ("one", "five")}
        miss = (
            (part.five - part.orders).abs().groupby([part.method, part.seed]).sum() / by.orders
        ).unstack(0).reindex(PANEL)
        further = int((over["five"][SAID].abs() > over["five"][PLANNER].abs()).sum())
        rows.append(
            [
                name,
                f"{len(part) / f.method.nunique() / len(PANEL):.1f}",
                *(f"{over['one'][x].mean():+.2%}" for x in names),
                *(f"{over['five'][x].mean():+.2%}" for x in names),
                f"{miss[PLANNER].mean():.2%}",
                f"{miss[SAID].mean():.2%}",
                f"{further}",
            ]
        )
    return table(
        [
            "Phase of the year",
            "Weeks a year",
            "Forecast over orders, one week ahead: no reports",
            "Comparator",
            "Every report",
            "Five weeks ahead: no reports",
            "Comparator",
            "Every report",
            "Weekly miss five weeks ahead: comparator",
            "Every report",
            f"Years of {len(PANEL)} every report is further from orders, five weeks ahead",
        ],
        rows,
    )


def where(accuracy):
    """One-week store error over every shop and product, beside the error inside event scopes."""
    dev = accuracy[accuracy.seed != TOUR]
    by = dev.groupby(["method", "seed"]).sum(numeric_only=True)
    views = {
        "every": (by.scaled / by.valid).unstack(0),
        "during": (by.event_scaled / by.event_valid).unstack(0),
        "after": (by.after_scaled / by.after_valid).unstack(0),
    }
    rows = []
    for label, name in (
        ("Base, no reports", NONE),
        ("Comparator (Sela's two reports)", PLANNER),
        (SAID, SAID),
        (ORACLE, ORACLE),
    ):
        better = (
            "" if name == PLANNER
            else " · ".join(str(int((v[name] < v[PLANNER]).sum())) for v in views.values())
        )
        rows.append([label, *(f"{v[name].mean():.4f}" for v in views.values()), better])
    said = by.xs(SAID)
    unscored = dev[(dev.method == SAID) & (dev.valid == 0)]
    weeks = unscored.groupby("seed").size()
    lost = int((unscored.groupby("seed").event_cells.sum() > 0).sum())
    note = (
        f"Event scopes hold {(said.event_valid / said.valid).mean():.1%} of the scored cells during "
        f"events and {(said.after_valid / said.valid).mean():.1%} in the four weeks after. An error "
        "is scaled by the shop and product's own mean absolute change from the same week a year "
        f"before. That needs 60 weeks of records, so the first {int(weeks.max()) if len(weeks) else 0} "
        f"weeks of each charged year are not scored. In {lost} of the {len(PANEL)} years an event "
        "is running in one of those weeks."
    )
    return (
        table(
            [
                "Ledger",
                "Every shop and product",
                "Inside event scopes, during",
                "In the four weeks after",
                f"Years of {len(PANEL)} better than the comparator: everywhere · during · after",
            ],
            rows,
        )
        + "\n\n"
        + note
    )


def end(paths):
    """South's end date by what the forecaster assumes of a report that has none."""
    base = pick(paths, PLANNER)
    untold = pick(paths, "south · whether")
    rows = []
    for label, name in (
        ("lasts a year past the records (the registered row)", "south · end"),
        ("runs through the coming two weeks, moved on at every close", "south · end, two weeks more"),
        ("runs through the coming week, moved on at every close", "south · end, a week more"),
    ):
        worth = paired(pick(paths, name), pick(paths, SAID), base)
        share = shapley(_split(paths, SAID, name))
        without = paired(untold, pick(paths, name), base)
        rows.append(
            [
                label,
                signed(worth["saving"]),
                f"{worth['pct']:+.2%}",
                f"{signed(worth['low'])} to {signed(worth['high'])}",
                f"{worth['wins']}–{worth['losses']}",
                signed(share["buyer"]),
                f"{signed(without['saving'])} ({signed(without['low'])} to {signed(without['high'])})",
            ]
        )
    return table(
        [
            "Given South's report with no end, the forecaster assumes the lift",
            "The end date is then worth, a year",
            "Of comparator cost",
            "95% interval",
            "Years won–lost",
            "Of it through purchasing",
            "The report without its end, against not being told of South",
        ],
        rows,
    )


def phases(frame, notice):
    """South's report by where in the year it pays, against the same ledger without it."""
    f = _phased(frame, notice)
    f["saving"] = f["cost without"] - f["cost with"]
    f["sales"] = supply.MARGIN * (f["lost without"] - f["lost with"])
    by = f.groupby(["phase", "seed"])[
        ["saving", "sales", "forecast with", "forecast without"]
    ].sum()
    weeks = f.groupby(["phase", "seed"]).size()
    rows = []
    for name in (*PHASES, "The whole year"):
        part = by.groupby("seed").sum() if name == "The whole year" else by.loc[name]
        part = part.reindex(PANEL, fill_value=0.0)
        count = len(f) / len(PANEL) if name == "The whole year" else weeks.loc[name].sum() / len(PANEL)
        rows.append(
            [
                name,
                f"{count:.1f}",
                f"{part['forecast with'].sum() / part['forecast without'].sum() - 1:+.2%}",
                signed(part.saving.mean()),
                signed(part.sales.mean()),
                signed((part.saving - part.sales).mean()),
                f"{int((part.saving > 0).sum())}–{int((part.saving < 0).sum())}",
            ]
        )
    return table(
        [
            "Phase of the year",
            "Weeks a year",
            "Company forecast with South's report over without",
            "South's report saves, a year",
            "Of it in lost sales",
            "Of it in stock and write-offs",
            "Years better–worse",
        ],
        rows,
    )


def own(result, paths):
    """Each ledger at the buffers tuned for it, against the comparator at its own (Amendment F)."""
    names = {PLANNER: "Comparator (Sela's two reports)", SAID: SAID, ORACLE: ORACLE}
    base = pd.Series(result[PLANNER][1], index=PANEL)
    rows = []
    for name, label in names.items():
        setting, costs = result[name]
        costs = pd.Series(costs, index=PANEL)
        row = [label, buffers(setting), f"{costs.mean():,.1f}", f"{pick(paths, name).mean():,.1f}"]
        if name == PLANNER:
            row += ["", "", "", ""]
        else:
            r = paired(base, costs)
            row += [
                signed(r["saving"]),
                f"{r['pct']:+.2%}",
                f"{signed(r['low'])} to {signed(r['high'])}",
                f"{r['wins']}–{r['losses']}",
            ]
        rows.append(row)
    first = table(
        [
            "Ledger",
            "Buffers tuned for it (depot · cover · materials)",
            "Cost a year at those buffers",
            "Cost a year at the base's buffers",
            "Saving against the comparator, each at its own buffers",
            "Of comparator cost",
            "95% interval",
            "Years won–lost",
        ],
        rows,
    )
    # The same two forecasts at each buffer set, and the comparator alone moved between the sets.
    here, told = pick(paths, PLANNER), pick(paths, SAID)
    told_own = pd.Series(result[SAID][1], index=PANEL)
    moved = pd.Series(result[CROSSED][1], index=PANEL)
    cross = []
    for label, a, b in (
        ("Both at the base's buffers (the deciding line)", here, told),
        ("Both at the buffers tuned for every report", moved, told_own),
        ("The comparator at the base's, every report at its own", here, told_own),
        ("No change in reports: the comparator at the base's buffers against itself at the other set", here, moved),
    ):
        r = paired(a, b, here)
        cross.append(
            [
                label,
                signed(r["saving"]),
                f"{r['pct']:+.2%}",
                f"{signed(r['low'])} to {signed(r['high'])}",
                f"{r['wins']}–{r['losses']}",
            ]
        )
    second = table(
        ["Comparison", "Saving a year", "Of comparator cost", "95% interval", "Years won–lost"], cross
    )
    return first + "\n\n" + second


def variants(paths):
    base = pick(paths, PLANNER)
    known = paired(base, pick(paths, KNOWN))["saving"]
    rows = []
    for name in (
        SAID,
        ORACLE,
        "A week late",
        "First word only",
        "Ends said a week early",
        "Ends said a week late",
        "Reopening said a week late",
        "Unverified",
        AROUND,
        APART,
        NONE,
        KNOWN,
    ):
        beside = ""
        if name != SAID:
            r = paired(pick(paths, SAID), pick(paths, name))
            beside = (
                f"{signed(r['saving'])} ({signed(r['low'])} to {signed(r['high'])}), "
                f"{r['wins']}–{r['losses']}"
            )
        rows.append([*line(name, paired(base, pick(paths, name)), known), beside])
    return table(
        [
            "Ledger",
            *HEAD,
            "Against every report as said: saving, 95% interval, years cheaper–dearer",
        ],
        rows,
    )


def finance(frame):
    by = frame[frame.seed != TOUR].groupby(["method", "seed"]).sum()
    rate = (by.error / by.cases).groupby("method").mean()
    return table(
        ["Ledger", "Four-week company sales forecast, mean absolute error"],
        [[name, f"{rate[name]:.3%}"] for name in (NONE, PLANNER, SAID, ORACLE)],
    )


def specific(frame):
    rows = [
        [int(r.seed), int(r.admitted), int(r.forecast), int(r.plan), int(r["false claim used"])]
        for _, r in frame.iterrows()
    ]
    return table(
        [
            "Seed",
            "Inert items admitted",
            "Forecast cells moved",
            "Plan or cost cells moved",
            "Closes a false claim was used",
        ],
        rows,
    )


def events(paths, notice):
    """Amendment D's prediction for each event's report beside what the report was worth."""
    base = pick(paths, PLANNER)
    dev = notice[notice.seed != TOUR]
    rows = []
    for e in EVENTS:
        n = dev[dev.event == e]
        whole = paired(pick(paths, f"{e} · whether"), pick(paths, SAID), base)
        seen = n.orders_close.notna()
        ahead = int((n.heard_close[seen] < n.orders_close[seen]).sum() + (~seen).sum())
        rows.append(
            [
                e,
                f"{n.cases.mean():+,.0f}",
                f"{(n.heard_close <= 0).sum()}",
                f"{ahead}",
                signed(whole["saving"]),
                f"{whole['pct']:+.3%}",
                f"{signed(whole['low'])} to {signed(whole['high'])}",
            ]
        )
    return table(
        [
            "Event",
            "Cases a year",
            "Years the first to know is in time for the start week's plan",
            "Years they are a close ahead of the orders, or the orders never show it",
            "The whole report was worth",
            "Of comparator cost",
            "95% interval",
        ],
        rows,
    )


RELEASED = [
    [
        "PW2b · weekly depot dispatch, stock reset each week",
        "Planner (the worker with her two reports)",
        "819,908",
        "+2,705 (+0.33%)",
        "+486 to +4,923",
        "0.020",
        "11",
        "+0.40%",
        "fail · pass · fail · pass",
    ],
    [
        "PW2c · daily depot targets, stock carried, plant on its historical path",
        "Planner (the worker with her two reports)",
        "42,795",
        "-101 (-0.24%)",
        "-246 to +44",
        "0.159",
        "4",
        "-0.24%",
        "fail · pass · fail · pass",
    ],
]


def attempts(data):
    """The three company attempts on the same 16 development years."""
    paths = data["paths"]
    said = paired(pick(paths, PLANNER), pick(paths, SAID))
    oracle = paired(pick(paths, PLANNER), pick(paths, ORACLE))
    words = decision(data).split("\n")[0]
    gates = " · ".join(w.split()[-1].rstrip(".") for w in words.split(" · ")[1:])
    mine = [
        "PW2d · depots, plant schedule and purchasing on one forecast",
        f"{BASE} rule, buffers tuned, with her two reports",
        f"{said['base']:,.1f}",
        f"{signed(said['saving'])} ({said['pct']:+.2%})",
        f"{signed(said['low'])} to {signed(said['high'])}",
        f"{said['p']:.3f}",
        f"{said['wins']}",
        f"{oracle['pct']:+.2%}",
        gates,
    ]
    return table(
        [
            "Attempt and decision",
            "Comparator",
            "Comparator cost a year",
            "Perfect as said saves",
            "95% interval",
            "p",
            "Years won, of 16",
            "Perfect oracle",
            "Cost · during · after · specificity",
        ],
        [*RELEASED, mine],
    )


def exhibits(data, chosen=None):
    paths = data["paths"]
    return {
        "pw2d-decision": decision(data),
        "pw2d-attempts": attempts(data),
        "pw2d-candidates": candidates(paths),
        "pw2d-year": year(paths),
        "pw2d-answers": answers(paths, data["notice"]),
        "pw2d-events": events(paths, data["notice"]),
        "pw2d-ledgers": variants(paths),
        "pw2d-seeds": seeds(data),
        "pw2d-phases": phases(data["south"], data["notice"]),
        "pw2d-finance": finance(data["finance"]),
        "pw2d-specific": specific(data["specific"]),
        "pw2d-notice": notice_table(data["notice"]),
        "pw2d-clock": clock(data["notice"]),
        "pw2d-power": power(paths),
        "pw2d-shares": shares(paths),
        "pw2d-where": where(data["accuracy"]),
        "pw2d-level": level(data["level"], data["notice"]),
        "pw2d-end": end(paths),
    }


# ---------------------------------------------------------------------------
# The setup, measured before any report was costed.


def rules(blend_table, horizon):
    """One-week error for the candidate blends, then every rule by weeks ahead."""
    best = blend_table.sort_values("MASE").head(6)
    first = table(
        ["Blend (weeks / share)", "One-week store error"],
        [[name, f"{row.MASE:.4f}"] for name, row in best.iterrows()],
    )
    mase, bias, company = horizon["MASE"], horizon["bias"], horizon["company"]
    second = table(
        [
            "Rule",
            *(f"Store error, week {j}" for j in mase.columns),
            "Company forecast over orders, week 1",
            "Week 5",
            "Company miss, week 1",
            "Week 5",
        ],
        [
            [
                name,
                *(f"{mase.loc[name, j]:.4f}" for j in mase.columns),
                f"{bias.loc[name, 1]:+.2%}",
                f"{bias.loc[name, 5]:+.2%}",
                f"{company.loc[name, 1]:.2%}",
                f"{company.loc[name, 5]:.2%}",
            ]
            for name in mase.index
        ],
    )
    return first + "\n\n" + second


def recovery(frame):
    rows = []
    for name in frame.index:
        rule, told = name.split(" · ")
        cells = (f"{frame.loc[name, c]:.4f}" for c in ("During", "After"))
        depot = (f"{frame.loc[name, c]:.2%}" for c in ("Depot during", "Depot after"))
        rows.append([rule, told, *cells, *depot])
    return table(
        ["Rule", "Reports", "Store error during", "After", "Depot miss during", "After"], rows
    )


def buffers(s):
    return f"{s.buffer[0]:g}, {s.buffer[1]:g} · {s.cover[0]:g}, {s.cover[1]:g} · {s.materials:g}"


def base(tuned):
    """tuned: rule -> (setting, mean annual cost). The cheapest of Amendment D's four is the base."""
    low = min(tuned[name][1] for name in RULES)
    rows = []
    for name, (s, cost) in tuned.items():
        mark = "base" if cost == low and name in RULES else ("" if name in RULES else "not a candidate")
        rows.append(
            [
                name,
                ", ".join(f"{q:g}" for q in s.buffer),
                ", ".join(f"{d:g}" for d in s.cover),
                f"{s.materials:g}",
                f"{cost:,.1f}",
                mark,
            ]
        )
    return table(
        [
            "Rule",
            "Depot buffer in error spreads (chilled, ambient)",
            "Plant cover days (chilled, ambient)",
            "Material cover weeks",
            "Mean annual cost, no reports",
            "",
        ],
        rows,
    )


def parts(frame):
    """Where the base's year goes, and how much of it an event could have touched."""
    mean = frame.groupby("arm").mean(numeric_only=True)
    b = mean.loc["Base, no reports"]
    lines = [c for c in frame.columns if c.startswith("full ")]
    first = table(
        ["Part of the base's year, no reports", "A year", "Of the year"],
        [
            ["Lost sales", f"{b['lost sales']:,.1f}", f"{b['lost sales'] / b.cost:.1%}"],
            ["Write-offs", f"{b['write-offs']:,.1f}", f"{b['write-offs'] / b.cost:.1%}"],
            ["Financing finished stock", f"{b['finished stock']:,.1f}", f"{b['finished stock'] / b.cost:.1%}"],
            ["Financing materials", f"{b.materials:,.1f}", f"{b.materials / b.cost:.1%}"],
            ["Total", f"{b.cost:,.1f}", "100.0%"],
        ],
    )
    facts = table(
        ["The base's year in cases", ""],
        [
            ["Cases ordered", f"{b.cases:,.0f}"],
            ["Cases lost", f"{b['lost cases']:,.0f} ({b['lost cases'] / b.cases:.3%})"],
            ["of them chilled", f"{b['lost chilled']:,.0f}"],
            ["of them in the week of 12 May, which has six public holidays", f"{b['holiday week lost']:,.0f}"],
            ["Cases written off in the year", f"{b['written off']:,.0f}"],
            ["Cases written off in the ten weeks before it, not charged", f"{b['written off before']:,.0f}"],
            ["Chilled stock, days of orders", f"{b['chilled days']:.1f}"],
            ["Ambient stock, days of orders", f"{b['ambient days']:.1f}"],
            ["Materials, weeks of use", f"{b['material weeks']:.2f}"],
            ["Cases the plant could not make for want of materials", f"{b['held back']:,.0f}"],
            ["Weeks in which that happened", f"{b['weeks held back']:.1f}"],
            *(
                [f"{c[5:]}: days the schedule fills the line", f"{b[c]:.0%}"]
                for c in lines
            ),
            *(
                [f"{c[5:]}: output over capacity in its busiest quarter", f"{b['peak load ' + c[5:]]:.0%}"]
                for c in lines
            ),
        ],
    )
    scope = table(
        ["Cases the base loses in an event's depots and products, from its first week to four weeks after its end", "A year", "At the lost margin"],
        [
            [name[6:], f"{mean.loc[name, 'lost cases']:,.1f}", f"{0.26 * mean.loc[name, 'lost cases']:,.1f}"]
            for name in mean.index
            if name.startswith("scope ")
        ],
    )
    return (
        first
        + "\n\n"
        + facts
        + "\n\n"
        + scope
        + f"\n\nThe bar, 1% of the base's year, is {BAR * b.cost:,.1f}. One unit is the price of one "
        f"case, so the base's whole charged year is {b.cost / b.cases:.2%} of the cases ordered, and "
        f"the bar is the margin on {BAR * b.cost / supply.MARGIN:.0f} cases."
    )


def foresight(frame, retuned=None):
    """Every order known in advance, at the base's buffers: each decision alone and all three.

    retuned: (setting, cost) with every order known and the buffers tuned for that.
    """
    cost = frame[frame.arm.isin(("Base, no reports", "All three", *(f"{d} alone" for d in DECISIONS)))]
    wide = cost.pivot(index="seed", columns="arm", values="cost").reindex(PANEL)
    b = wide["Base, no reports"]
    rows = []
    for label, name in (
        ("All three decisions", "All three"),
        *((ROLE[d] + " alone", f"{d} alone") for d in DECISIONS),
    ):
        r = paired(b, wide[name])
        rows.append(
            [
                label,
                signed(r["saving"]),
                f"{r['pct']:+.2%}",
                f"{signed(r['low'])} to {signed(r['high'])}",
                f"{r['wins']}–{r['losses']}",
            ]
        )
    out = table(
        ["Every order known to", "Saving a year", "Of the base's cost", "95% interval", "Years won–lost"],
        rows,
    )
    if retuned is None:
        return out
    setting, cost = retuned
    return out + (
        f"\n\nWith every order known and the buffers tuned for that ({buffers(setting)}), the year "
        f"costs {cost:,.1f}, which is {b.mean() - cost:,.1f} ({1 - cost / b.mean():.1%}) under the base."
    )


def holdout(frame):
    rows = [
        [
            r["tuned on"],
            buffers(r.setting),
            f"{r['cost on its own years']:,.1f}",
            f"{r['cost on the other years']:,.1f}",
            f"{r['other years, tuned on all sixteen']:,.1f}",
            f"{r['cost on the other years'] / r['other years, tuned on all sixteen'] - 1:+.2%}",
        ]
        for _, r in frame.iterrows()
    ]
    return table(
        [
            "Buffers tuned on years",
            "Buffers (depot · cover · materials)",
            "Cost on those years",
            "Cost on the other eight",
            "The other eight under the buffers tuned on all sixteen",
            "Dearer when not tuned on them",
        ],
        rows,
    )


def reports(frame):
    return table(
        [
            "Event",
            "Years its reports moved a forecast",
            "Years a report was withdrawn as contradicted",
            "Years its reports moved a forecast with the event removed",
        ],
        [
            [e, int(r.moved), int(r.withdrawn), int(r["moved without the event"])]
            for e, r in frame.iterrows()
        ],
    )


def setup(chosen):
    return {
        "pw2d-rules": rules(chosen["blends"], chosen["horizon"]),
        "pw2d-recovery": recovery(chosen["recovery"]),
        "pw2d-base": base(chosen["tuned"]),
        "pw2d-parts": parts(chosen["parts"]),
        "pw2d-foresight": foresight(chosen["parts"], chosen["known tuned"]),
        "pw2d-holdout": holdout(chosen["holdout"]),
        "pw2d-reports": reports(chosen["reports"]),
        "pw2d-lean": lean(chosen["lean"]),
    }


def robust(runs):
    """runs: label -> (setting, paths frame). The deciding comparison under each change, with no verdict."""
    rows = []
    for label, (s, paths) in runs.items():
        said = paired(pick(paths, PLANNER), pick(paths, SAID))
        oracle = paired(pick(paths, PLANNER), pick(paths, ORACLE))
        known = paired(pick(paths, PLANNER), pick(paths, KNOWN))
        end = paired(pick(paths, "south · end"), pick(paths, SAID), pick(paths, PLANNER))
        rows.append(
            [
                label,
                buffers(s),
                f"{said['base']:,.1f}",
                signed(said["saving"]),
                f"{said['pct']:+.2%}",
                f"{signed(said['low'])} to {signed(said['high'])}",
                f"{said['wins']}–{said['losses']}",
                f"{oracle['pct']:+.2%}",
                f"{signed(known['saving'])} ({known['pct']:+.1%})",
                f"{signed(end['saving'])} ({signed(end['low'])} to {signed(end['high'])})",
                f"{pick(paths, PLANNER, column='weeks short').mean():.1f}",
            ]
        )
    return table(
        [
            "Change",
            "Buffers (depot · cover · materials)",
            "Comparator cost",
            "Saving as said",
            "Of comparator",
            "95% interval",
            "Years won–lost",
            "Perfect oracle",
            "Knowing every order saves",
            "South's end date is worth",
            "Weeks a year the comparator's plant waits for materials",
        ],
        rows,
    )


def basepairs(paths, runs):
    """Each plain rule's no-report cost at its own tuned buffers, paired against the base's."""
    blend = pick(paths, NONE)
    told = paired(pick(paths, PLANNER), pick(paths, SAID))
    rows = [
        [
            f"{BASE} (the base)",
            f"{blend.mean():,.1f}",
            "",
            "",
            "",
            "",
            f"{signed(told['saving'])} ({signed(told['low'])} to {signed(told['high'])})",
        ]
    ]
    for name in ("Adjusted 4", "Adaptive", "Damped blend", "Calendar"):
        frame = runs[f"{name} as the base"][1]
        other = pick(frame, NONE)
        r = paired(other, blend)
        said = paired(pick(frame, PLANNER), pick(frame, SAID))
        rows.append(
            [
                name,
                f"{other.mean():,.1f}",
                signed(r["saving"]),
                f"{signed(r['low'])} to {signed(r['high'])}",
                f"{r['p']:.3f}",
                f"{r['wins']}",
                f"{signed(said['saving'])} ({signed(said['low'])} to {signed(said['high'])})",
            ]
        )
    return table(
        [
            "Rule",
            "Cost a year with no reports, at its own buffers",
            f"Dearer than the {BASE.lower()} by",
            "95% interval",
            "p",
            f"Years of {len(PANEL)} the {BASE.lower()} is cheaper",
            "Under this rule every report saves",
        ],
        rows,
    )


READERS = {"all": "Every decision", **ROLE}


def lean(frame):
    """The no-report forecast scaled, by which decisions read the scaled one."""
    wide = frame.pivot(index="seed", columns=["reads", "factor"], values="cost").reindex(PANEL)
    plain = wide["", 1.0]
    rows = []
    for who, label in READERS.items():
        cells = []
        for f in FACTORS:
            saving = plain - wide[who, f]
            cells.append(f"{signed(saving.mean())} ({int((saving > 0).sum())})")
        rows.append([label, *cells])
    return (
        table(["Scaled forecast read by", *(f"{f - 1:+.1%}" for f in FACTORS)], rows)
        + f"\n\nEach cell is the saving a year against the forecast as it is, with no report in either, "
        f"and in brackets the years of {len(PANEL)} in which the scaled forecast is cheaper. "
        f"As it is, the year costs {plain.mean():,.1f}."
    )


def after(paths, runs, own_result, floor):
    """The tables that need the robustness runs."""
    return {
        "pw2d-robust": robust(runs),
        "pw2d-own": own(own_result, paths),
        "pw2d-basepairs": basepairs(paths, runs),
        "pw2d-floor": lean(floor),
    }
