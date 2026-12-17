"""Render the data tour from the same standard tables a forecaster sees."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import MaxNLocator, StrMethodFormatter

from company.design import configuration
from make_samples import south_comparison
from sources import load_tables

OUTPUT = Path("docs/charts")
INK, TEAL, ORANGE, SLATE = "#172F46", "#00776F", "#BD4F23", "#4A6286"
DAY = pd.Timedelta(days=1)


def daily(rows, field="cases", date="date"):
    totals = rows.groupby(date)[field].sum()
    totals.index = pd.to_datetime(totals.index)
    return totals


class Chart:
    """Frame each interval with neighboring days and align missing orders to zero."""

    def __init__(self, spec, title, *, before=14, after=14, panels=1, bands=None, years=None):
        start = pd.Timestamp(spec["start"])
        end = start + (spec["days"] - 1) * DAY
        self.dates = pd.date_range(start - before * DAY, end + after * DAY)
        height = 3.2 if panels == 1 else 4.9
        self.fig, axes = plt.subplots(panels, 1, figsize=(9, height), sharex=True, squeeze=False)
        self.axes = axes[:, 0]
        self.fig.subplots_adjust(
            left=0.095, right=0.97, bottom=0.46 / height, top=1 - 0.86 / height, hspace=0.51
        )
        self.fig.text(0.029, 0.93, title, size=14, weight="bold", color=INK, va="center")
        period = f"{self.dates[0]:%d %b} – {self.dates[-1]:%d %b} {years or end.year}"
        self.fig.text(0.97, 0.93, period, color=SLATE, size=10, va="center", ha="right")

        for ax in self.axes:
            ax.set_axisbelow(True)
            ax.spines[:].set_visible(False)
            ax.grid(axis="y", color="#DFE6EB", linewidth=0.7)
            ax.yaxis.set_major_locator(MaxNLocator(4, integer=True, min_n_ticks=2))
            ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
            ax.tick_params(length=0, labelcolor=SLATE, pad=6, labelsize=9)
            ax.set_xlim(self.dates[0] - DAY / 2, self.dates[-1] + DAY / 2)
            ax.set_ylabel("Cases", color=SLATE, fontsize=9)
            for first, last in bands if bands is not None else [(start, end)]:
                ax.axvspan(first - DAY / 2, last + DAY / 2, color="#F6EFDC", lw=0, zorder=-1)

        stride = 3 if len(self.dates) < 28 else 7
        self.axes[-1].set_xticks(self.dates[::stride])
        self.axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))

    def series(self, values, label, *, panel=0, color=TEAL, reference=False, bars=False):
        ax = self.axes[panel]
        values = values.reindex(self.dates, fill_value=0)
        if bars:
            ax.bar(self.dates, values, color=color, label=label, width=0.74)
        elif reference:
            ax.plot(self.dates, values, color=SLATE, label=label, lw=1.8, ls="--", zorder=4)
        else:
            ax.plot(
                self.dates,
                values,
                color=color,
                label=label,
                lw=2.2,
                marker="o" if len(self.dates) < 70 else None,
                ms=3.5,
                clip_on=False,
            )

    def save(self, name):
        for ax in self.axes:
            ax.set_ylim(bottom=0, top=max(1, ax.get_ylim()[1] * 1.08))
            ax.legend(
                frameon=False,
                loc="lower left",
                bbox_to_anchor=(0, 1.025),
                ncols=3,
                borderaxespad=0,
                labelcolor=INK,
                fontsize=9.5,
            )
        self.fig.savefig(OUTPUT / f"{name}.png", dpi=135, metadata={"Software": "Context Loop"})
        plt.close(self.fig)


def order_charts(events, tables):
    orders, stock = tables["orders"], tables["stock"]
    items = tables["items"]
    spec = events["fridge"]
    selected = orders.customer.isin(spec["customers"])
    chilled = orders.sku.isin(items.loc[items.storage.eq("chilled"), "sku"])
    region = orders.loc[selected, "depot"].iat[0]
    # Show complete planning weeks. The break crosses a Sunday cutoff.
    start = pd.Timestamp(spec["start"])
    end = start + (spec["days"] - 1) * DAY
    chart = Chart(
        spec,
        "Chilled orders during a fridge failure",
        before=7 + start.dayofweek,
        after=13 - end.dayofweek,
        panels=2,
    )
    mondays = chart.dates[::7]
    for ax in chart.axes:
        for monday in mondays[1:]:
            ax.axvline(monday - DAY / 2, color=SLATE, ls=":", lw=1, zorder=0)
    chart.axes[-1].set_xticks(mondays.union([start, end + DAY]))
    chart.axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%a %d %b"))
    store = spec["customers"][0]
    chart.series(daily(orders[selected & chilled]), f"{store} chilled")
    chart.series(daily(orders[selected & ~chilled]), f"{store} ambient", color=ORANGE)
    chart.series(
        daily(orders[~selected & chilled & orders.depot.eq(region)]),
        f"Other {region} stores, chilled",
        panel=1,
    )
    chart.save("fridge")

    spec = events["south"]
    comparison = south_comparison(spec, orders)
    comparison.index = pd.to_datetime(comparison.index)
    chart = Chart(spec, "Juice orders at affected South stores")
    chart.series(comparison.south_stores, "South stores")
    chart.series(
        comparison.scaled_reference,
        "Same products at other depots, scaled to the prior 14 days",
        reference=True,
    )
    chart.save("south")

    for name, title in [
        ("kiosks", "Kiosk orders and depot availability"),
        ("renovation", "Orders at a grocery during renovation"),
        ("promotion", "Promoted products at one independent grocery"),
        ("false_claim", "Orders during a reported promotion"),
    ]:
        spec = events[name]
        rows = orders[orders.customer.isin(spec["customers"])]
        if "products" in spec:
            rows = rows[rows.sku.isin(spec["products"])]
        chart = Chart(spec, title, panels=2 if name == "kiosks" else 1)
        actual = daily(rows).reindex(chart.dates, fill_value=0)
        prior = actual.iloc[:14]
        typical = prior.groupby(prior.index.dayofweek).mean()
        baseline = pd.Series(chart.dates.dayofweek.map(typical), index=chart.dates)
        label = f"Orders from {', '.join(spec['customers'])}"
        if name == "promotion":
            label += f" ({', '.join(spec['products'])})"
        chart.series(actual, label)
        chart.series(baseline, "Prior two weeks by weekday", reference=True)
        if name == "kiosks":
            depot = rows.depot.iat[0]
            local = stock[stock.site.eq(depot)]
            lowest = local.groupby("date").cases.min()
            lowest.index = pd.to_datetime(lowest.index)
            chart.series(lowest, f"Lowest closing stock of any {depot} item", panel=1)
            chart.series(
                daily(local, "unfilled"), f"Unfilled cases across {depot}", panel=1, color=ORANGE
            )
        chart.save(name)


def control_charts(controls, tables):
    spec = controls["holiday"]
    first = pd.Timestamp(spec["start"])
    second = first + spec["cycle_days"] * DAY
    previous = first.replace(year=second.year)
    bands = [(date, date + (spec["days"] - 1) * DAY) for date in (second, previous)]
    chart = Chart(
        {**spec, "start": second},
        "Total orders by calendar date",
        before=8,
        after=(previous - second).days + 8,
        bands=bands,
        years=f"·  {first.year} and {second.year}",
    )
    total = daily(tables["orders"])
    chart.series(total, str(second.year))
    prior = total.reindex(chart.dates - pd.DateOffset(years=1)).set_axis(chart.dates)
    chart.series(prior, str(first.year), color=ORANGE)
    chart.save("holiday")

    spec = controls["transfers"]
    depot, sku = spec["origin"], spec["sku"]
    wms, erp = tables["dispatches"], tables["invoices"]
    sales = wms[wms.origin.eq(depot) & wms.sku.eq(sku) & wms.kind.eq("sale")]
    billed = erp[erp.depot.eq(depot) & erp.sku.eq(sku)]
    chart = Chart(spec, f"{depot} {sku} sales by dispatch date", before=7, after=7)
    chart.series(daily(sales), "Warehouse sales")
    chart.series(daily(billed, date="dispatch_date"), "Invoiced cases", reference=True)
    chart.save("transfers")

    spec = controls["stockout"]
    depot, sku = spec["depot"], spec["sku"]
    stock = tables["stock"]
    local = stock[stock.site.eq(depot) & stock.sku.eq(sku)]
    chart = Chart(spec, f"{depot} {sku} runs out of stock", before=7, after=9, panels=2)
    chart.series(daily(local), "Closing stock")
    chart.series(daily(local, "unfilled"), "Unfilled orders", panel=1, bars=True, color=ORANGE)
    chart.save("stockout")


def comparison_chart(name, spec, tables):
    """Use matched products and channels, normalizing the peers before the incident."""
    stores, orders = tables["customers"], tables["orders"]
    chosen = stores.customer.isin(spec["customers"])
    depot = stores.loc[chosen, "depot"].iat[0]
    channels = stores.loc[chosen, "channel"].unique()
    peers = stores[stores.depot.eq(depot) & stores.channel.isin(channels) & ~chosen]
    if "products" in spec:
        orders = orders[orders.sku.isin(spec["products"])]
    selected = daily(orders[orders.customer.isin(spec["customers"])])
    other = daily(orders[orders.customer.isin(peers.customer)])
    title = {
        "shelf": "Chilled orders after a shelf change",
        "cooler": "Chilled orders after a second cooler arrives",
        "hotel": "Juice orders near a partly closed hotel",
        "drift": "A store with an unexplained decline",
    }[name]
    chart = Chart(spec, title, before=84, after=28 if name == "hotel" else 0)
    # Include the six days before the plotted range in the first trailing average.
    dates = pd.date_range(chart.dates[0] - 6 * DAY, chart.dates[-1])
    selected = selected.reindex(dates, fill_value=0)
    other = other.reindex(dates, fill_value=0)
    prior = chart.dates[:84]
    share = selected.loc[prior].sum() / other.loc[prior].sum()
    chart.series(selected.rolling(7).mean(), f"{', '.join(spec['customers'])}, trailing seven days")
    chart.series(
        other.rolling(7).mean() * share,
        f"{depot} peers, scaled to the prior 12 weeks",
        reference=True,
    )
    ax = chart.axes[0]
    ax.set_ylabel("Cases per day")
    ax.set_xticks(chart.dates[:: 7 * max(1, round(len(chart.dates) / 56))])
    chart.save(name)


def main(root=Path("data")):
    settings = configuration(1731)
    tables = load_tables(root)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    order_charts(settings["events"] | settings["controls"], tables)
    control_charts(settings["controls"], tables)
    for name in ("hotel", "shelf", "cooler"):
        comparison_chart(name, settings["events"][name], tables)
    comparison_chart("drift", settings["background"]["drift"], tables)


if __name__ == "__main__":
    main()
