"""Small daily checks against native control reports, plus one cross-system tie."""

import json
from pathlib import Path

import pandas as pd

from sources import load_tables


def _billing(tables, cutoff):
    """Use dispatch day on both sides. Match by depot and SKU, never by posting day."""
    loads = tables["dispatches"]
    sales = loads[loads.kind.eq("sale") & loads.date.le(cutoff)]
    invoices = tables["invoices"]
    billed = invoices[invoices.date.le(cutoff)]
    keys = ["date", "origin", "sku"]
    shipped = sales.groupby(keys).cases.sum()
    matched = billed.groupby(["dispatch_date", "depot", "sku"]).cases.sum()
    matched.index.names = keys
    gap = shipped.subtract(matched, fill_value=0)
    depots = set(tables["customers"].depot)
    internal = sales[sales.destination.isin(depots)].groupby(keys).cases.sum()
    issues = {}
    for key, delta in gap[gap.ne(0)].items():
        day, depot, sku = key
        if delta > 0 and internal.get(key, 0) == delta:
            why = (
                f"{depot} {sku}: {delta:.0f} cases went to another depot but were "
                "booked as sales. There is no customer invoice."
            )
        else:
            why = f"{depot} {sku}: warehouse sales minus invoiced cases = {delta:+.0f}."
        issues.setdefault(day, []).append(why)
    return matched.groupby(level="date").sum(), issues


def reconcile(tables, root=Path("data"), as_of=None):
    """Return one status per figure and operating day, plus message count.

    Pass an ISO cutoff to restrict billing to invoices posted by that day.
    A day awaiting billing stays unreconciled until the extract catches up.
    """
    root = Path(root)
    cutoff = as_of or max(tables["invoices"].date.max(), tables["stock"].date.max())
    if cutoff < tables["stock"].date.min():
        raise ValueError("The cutoff precedes the first operating day")
    checks = []
    for system in ("erp", "warehouse", "allocation", "sales"):
        native = pd.read_csv(root / system / "totals.csv", index_col="date")
        for figure, expected in native.items():
            name, metric = figure.split(".")
            frame = tables[name]
            date = "dispatch_date" if name == "invoices" else "date"
            if name == "invoices":
                frame = frame[frame.date.le(cutoff)]
            if metric == "sales":
                frame, metric = frame[frame.kind.eq("sale")], "cases"
            observed = frame.groupby(date)[metric].sum()
            pair = pd.concat([observed.rename("actual"), expected.rename("expected")], axis=1)
            pair = pair.loc[pair.index <= cutoff].rename_axis("date").reset_index()
            pair["source"] = system
            pair["figure"] = figure
            pair["reason"] = ""
            pair.loc[pair.actual.ne(pair.expected), "reason"] = (
                "Differs from the source close report."
            )
            if name == "invoices":
                pending = pair.date.gt("" if frame.empty else frame.dispatch_date.max())
                pair.loc[pending, "expected"] = float("nan")
                pair.loc[pending, "reason"] = "Awaiting invoice posting."
            checks.append(pair)

    # The advance schedule is controlled by issue day. Its execution dates
    # can be later than the close without revealing actual production.
    schedule = tables["production_plan"]
    actual = schedule.loc[schedule.issued <= cutoff].groupby("issued").planned_cases.sum()
    native = pd.read_csv(root / "erp" / "schedule_totals.csv", index_col="issued").planned_cases
    issued = (
        pd.concat(
            [actual.rename("actual"), native[native.index <= cutoff].rename("expected")], axis=1
        )
        .rename_axis("date")
        .reset_index()
    )
    issued["source"] = "erp"
    issued["figure"] = "production_plan.planned_cases"
    issued["reason"] = ""
    issued.loc[issued.actual.ne(issued.expected), "reason"] = "Differs from schedule at issue."
    checks.append(issued)

    billed, issues = _billing(tables, cutoff)
    cross = next(f for f in checks if f.figure.iat[0] == "dispatches.sales").copy()
    cross["source"] = "warehouse vs ERP"
    cross["expected"] = cross.date.map(billed)
    cross["reason"] = cross.date.map(lambda d: " ".join(issues.get(d, [])))
    cross.loc[cross.expected.isna(), "reason"] = "No invoice posted for this dispatch day yet."
    checks.append(cross)

    # Count the raw JSONL records independently, including an empty inbox.
    count = 0
    for path in (root / "messages").glob("*.jsonl"):
        with path.open(encoding="utf-8") as file:
            count += sum(json.loads(line)["timestamp"][:10] <= cutoff for line in file)
    seen = sum(ts[:10] <= cutoff for ts in tables["messages"].timestamp)
    checks.append(
        pd.DataFrame(
            [
                {
                    "date": cutoff,
                    "source": "messages",
                    "figure": "messages.count",
                    "expected": count,
                    "actual": seen,
                    "reason": "" if count == seen else "Message count differs.",
                }
            ]
        )
    )
    report = pd.concat(checks, ignore_index=True)
    report["as_of"] = cutoff
    report["status"] = report.reason.map(lambda reason: "unreconciled" if reason else "ties")
    return report[["as_of", "date", "source", "figure", "actual", "expected", "status", "reason"]]


if __name__ == "__main__":
    report = reconcile(load_tables())
    failures = report[report.status.eq("unreconciled")]
    print(
        f"{len(report) - len(failures):,} ties, {len(failures):,} unreconciled as of {report.as_of.iat[0]}"
    )
    if not failures.empty:
        print(failures.to_string(index=False))
