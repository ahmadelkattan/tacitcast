"""Ex-post accounting only. Never imported by the decision worker."""

from collections import Counter

from company.commitment import at
from company.lot import Lot
from loop.pw4.desk import ARMS

from .reference import matched
from .run import MODES
from .worlds import allocated, cases

STAGES = (
    "discovered",
    "read",
    "sound",
    "timely",
    "changed",
    "better",
    "unchanged_right",
    "optimal",
    "purchase_right",
)
BURDEN = (
    "perceived",
    "proposed",
    "held",
    "sent",
    "answered",
    "resolved",
    "consequential",
)


def settle(terms, awarded, buy, sent, reserve):
    lot = Lot(extra=terms["extra"])
    missed, left, _ = lot.settle(buy, awarded)
    parts = {
        "missed": missed * lot.shortage,
        "expired": left * lot.writeoff,
        "fee": sent * terms["fee"],
        "attention": sent * terms["interruption"],
        "premium": reserve * terms["premium"],
    }
    return dict(**parts, total=sum(parts.values()))


def stages(day, row, awarded, reference):
    """Assess explicit evidence through 16:05 separately from punctuality.

    Use the authoritative book if present. Otherwise use the final report,
    including an eventual late one. The Tuesday book never counts as discovery.
    """
    start, final = row["start"], row["final"]
    feed = [e for e in row["feed"] if e["message"]["received"] <= day.when(at(16, 5))]
    orders = [e for e in feed if e["message"]["source"] == "erp"]
    retired = {e["message"]["replaces"] for e in feed}
    claims = [
        e
        for e in feed
        if e["message"]["text"].strip()
        and e["message"]["id"] not in retired
        and (
            e["message"]["id"].endswith("/disclosure")
            or e["saying"]
            and e["saying"]["kind"] in ("yes", "no")
        )
    ]
    fact = (orders or claims or [None])[-1]
    result = {
        "discovered": bool(fact),
        "read": False,
        "sound": False,
        "timely": False,
        "changed": final["buy"] != start["prior_buy"],
    }
    if fact:
        m = fact["message"]
        if orders:
            stated = bool(m["posted"])
            read = True
            admitted = True
        else:
            if fact["saying"]:
                kind = fact["saying"]["kind"]
            else:
                claim = next(
                    m for m in day.world.routine if m.id.endswith("/disclosure")
                )
                kind = "yes" if allocated(claim.allocation) else "no"
            stated = kind == "yes"
            reading = fact["reading"] or {}
            read = reading.get("kind") == kind and (
                not stated or reading.get("amount") == str(day.terms.extra)
            )
            admitted = fact["version"]["status"] == kind
        on_time = m["received"] <= start["cut"]
        appropriate = (
            reference["buy"] == final["buy"]
            and reference["reserve"] == start["reserve"]
            and abs(reference["p"] - final["p"]) < 1e-8
        )
        result.update(
            read=read,
            sound=read and admitted and stated == awarded and appropriate,
            timely=on_time,
            fact=m["id"],
            admitted=admitted,
            used=final["source"] == m["id"],
            rule=appropriate,
        )
    return result


def score_one(day, row):
    t, start, final = row["terms"], row["start"], row["final"]
    ref, without = matched(row)
    awarded = bool(allocated(day.world.award))
    cost = settle(t, awarded, final["buy"], start["sent"], start["reserve"])
    freeze = settle(t, awarded, start["prior_buy"], False, False)["total"]
    ceiling = min(
        settle(t, awarded, buy, False, False)["total"] for buy in (True, False)
    )
    ref_cost = settle(t, awarded, ref["buy"], start["sent"], ref["reserve"])["total"]
    stage = stages(day, row, awarded, ref)
    stage.update(
        better=cost["total"] < freeze,
        unchanged_right=not stage["changed"] and cost["total"] == ceiling,
        optimal=cost["total"] == ceiling,
        purchase_right=cost["expired"] + cost["missed"] == ceiling,
    )
    replies = [e for e in row["feed"] if e["message"]["question"]]
    retired = {
        e["message"]["replaces"]
        for e in replies
        if e["message"]["received"] <= start["cut"]
    }
    burden = {k: start[k] for k in BURDEN[:4]}
    burden.update(
        answered=any(e["message"]["text"] for e in replies),
        resolved=any(
            e["version"]["status"] in ("yes", "no")
            and e["message"]["id"] not in retired
            and e["message"]["received"] <= start["cut"]
            for e in replies
        ),
        consequential=start["sent"] and ref["buy"] != without,
    )
    return {
        "awarded": awarded,
        "cost": cost,
        "ceiling": ceiling,
        "freeze": freeze,
        "reference": dict(**ref, cost=ref_cost, without_reply=without),
        "stage": stage,
        "burden": burden,
    }


def score(predictions):
    rows = []
    for mode in MODES:
        for name, days in cases():
            for week, day in enumerate(days, 1):
                group = {}
                for arm in ARMS:
                    row = predictions[mode, name, arm][week - 1]
                    scored = score_one(day, row)
                    group[arm] = scored["cost"]["total"]
                    rows.append(
                        dict(
                            mode=mode,
                            case=name,
                            week=week,
                            arm=arm,
                            **row,
                            **scored,
                            net=group["records"] - group[arm],
                        )
                    )
                for item in rows[-len(ARMS) :]:
                    item["vs_ordinary"] = group["ordinary"] - group[item["arm"]]
    return rows


def split(values):
    values = list(values)
    return {
        "pay": sum(x > 0 for x in values),
        "harm": sum(x < 0 for x in values),
        "zero": values.count(0),
    }


def summarize(rows):
    out = {}
    for mode in MODES:
        out[mode] = {}
        for arm in ARMS:
            items = [r for r in rows if r["mode"] == mode and r["arm"] == arm]
            pairs = Counter()
            ordinary = Counter()
            for r in items:
                pairs[r["case"]] += r["net"]
                ordinary[r["case"]] += r["vs_ordinary"]
            out[mode][arm] = {
                "origins": len(items),
                "net": sum(r["net"] for r in items),
                "by_case": split(pairs.values()),
                "pairs_vs_ordinary": split(ordinary.values()),
                "by_week": split(r["net"] for r in items),
                "vs_ordinary": split(r["vs_ordinary"] for r in items),
                "moves": dict(Counter(r["start"]["move"] for r in items)),
                "stages": {k: sum(r["stage"][k] for r in items) for k in STAGES},
                "burden": {k: sum(r["burden"][k] for r in items) for k in BURDEN},
                "costs": {
                    k: sum(r["cost"][k] for r in items) for k in items[0]["cost"]
                },
                "regret": sum(r["cost"]["total"] - r["ceiling"] for r in items),
                "vs_matched": sum(
                    r["reference"]["cost"] - r["cost"]["total"] for r in items
                ),
            }
    return out
