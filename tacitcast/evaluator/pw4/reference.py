"""Price and exercise using the same dated, admitted facts. No world argument."""

from fractions import Fraction as F

from company.lot import Lot, Signal, price


def planner(terms, feed, accuracy, *, sent, broad, cut, drop_replies=False):
    """Same contact and clock. Re-optimize protection and purchase independently.

    Fixing contact holds its signal and fees constant. Excluding a reply here
    deletes the thread but leaves the cost in place for the burden comparison.
    """
    lot = Lot(extra=terms["extra"])
    a = F(str(accuracy))
    ready = [
        entry
        for entry in feed
        if entry["message"]["received"] <= cut
        and not (drop_replies and entry["message"]["question"])
    ]

    def belief(through):
        rows = [e for e in ready if e["message"]["received"] <= through]
        orders = [e["message"] for e in rows if e["message"]["source"] == "erp"]
        if orders:
            return F(int(bool(orders[-1]["posted"]))), orders[-1]["id"], True
        versions = [e["version"] for e in rows if e["version"]]
        hint = next((v for v in versions if v["status"] == "lead"), None)
        prior = F(str(terms["hint_prior"])) if hint else F(1, 10)
        retired = {v["replaces"] for v in versions}
        active = [
            v
            for v in versions
            if v["status"] in ("yes", "no") and v["id"] not in retired
        ]
        if active:
            v = active[-1]
            return Signal(prior, a).posterior(v["status"] == "yes"), v["id"], True
        return prior, hint["id"] if hint else None, False

    p, before, known = belief(terms["opportunity"])
    now, perfect, sample = price(lot, Signal(p, a))
    if known or (broad and terms["orders"] > 3 and not terms["shared_topic"]):
        sample = 0
    after = now + (
        perfect if terms["early"] else sample * (1 - F(str(terms["omission"]))) * sent
    )
    spot = after * (F(1, 2) if terms["contested"] else 1)
    reserve = after - terms["premium"]
    take = lot.expected(p)
    protect = reserve > max(spot, take, 0)
    immediate = take > max(spot, reserve, 0)
    p_final, source, _ = belief(cut)
    lost = any(
        e["message"]["source"] == "supplier"
        and e["message"]["text"] == "Unprotected slot released elsewhere."
        for e in ready
    )
    commit = immediate or ((protect or not lost) and lot.expected(p_final) > 0)
    return {
        "buy": commit,
        "reserve": protect,
        "p": float(p if immediate else p_final),
        "source": before if immediate else source,
        "expected": float(
            max(spot, reserve, take, 0) - sent * (terms["fee"] + terms["interruption"])
        ),
    }


def matched(row):
    start = row["start"]
    args = (row["terms"], row["feed"], start["accuracy"])
    kw = {
        "sent": start["sent"],
        "broad": start["question"]
        == "Anything I should know about S01's orders for Thursday?",
        "cut": start["cut"],
    }
    answer = planner(*args, **kw)
    without = planner(*args, **kw, drop_replies=True)
    return answer, without["buy"]
