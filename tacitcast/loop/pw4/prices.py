"""Prices in hundredths of one case. A proposal is reversible until it binds."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Quote:
    delivery: str
    opportunity: str
    lock: str
    expiry: str
    owner: str
    directory: dict | None = None
    region: str = "South"
    extra: int = 40
    hint_prior: float = 0.50
    early: bool = False
    contested: bool = False
    orders: int = 1
    shared_topic: bool = False
    omission: float = 0.43
    fee: int = 20
    interruption: int = 5
    premium: int = 60

    @property
    def event(self):
        return "S01-J01-" + self.delivery.replace("-", "")

    @property
    def upside(self):
        return min(30, max(0, self.extra - 10)) * 100 - 2220

    def gain(self, p):
        return p * (self.upside + 2220) - 2220

    def locate(self, field):
        """Route through the owner of the record that would close this gap."""
        if self.directory is None:
            return self.owner
        candidates = [
            stage["owners"].get(self.region, stage["owners"].get("All"))
            for stage in self.directory.values()
            if field in stage["figures"]
        ]
        return candidates[0] if len(candidates) == 1 else None

    def gap(self):
        return self.event + "/allocation/" + self.owner

    def question(self, broad):
        if broad:
            return "Anything I should know about S01's orders for Thursday?"
        day = datetime.fromisoformat(self.delivery)
        return (
            f"Has S01 confirmed the extra J01 for {day.day} {day.strftime('%B')}? "
            "How many cases are ours alone, still firm?"
        )


def update(prior, accuracy, answer):
    if answer is None:
        return prior
    hit = accuracy if answer else 1 - accuracy
    mass = prior * hit + (1 - prior) * (1 - hit)
    return prior * hit / mass if mass else prior


def prices(q, p, a, *, informed=False, broad=False):
    """Price a specific contact or the compulsory broad contact at the same desk.

    The decision on an uninformative reply stays put. An omission can suppress
    only a contradictory report, the only one that could change this proposal.
    """
    buy = q.gain(p)
    now = max(0, buy)
    survival = 0.5 if q.contested else 1
    if q.early:
        passive = asked = p * max(0, q.upside)
    else:
        passive = asked = now
        if not informed and not (broad and q.orders > 3 and not q.shared_topic):
            yes = p * a * q.upside - (1 - p) * (1 - a) * 2220
            lift = max(0, yes) + max(0, buy - yes) - now
            asked += 0.80 * (1 - q.omission) * lift
    charge = q.fee + q.interruption
    # Insertion order breaks ties. A free hold keeps the usual PW2e
    # decision reversible for a buyer who already expects to take the lot.
    return {
        k: round(v, 8)
        for k, v in (
            ("keep", 0),
            ("wait", survival * passive),
            ("buy", buy),
            ("reserve", passive - q.premium),
            ("ask", survival * asked - charge),
            ("both", asked - q.premium - charge),
            ("ask+buy", buy - charge),
        )
    }


def choose(values, *, force=False, can_ask=False):
    calls = ("ask", "both", "ask+buy")
    allowed = [
        m
        for m in values
        if (m in calls and (can_ask or force)) or (m not in calls and not force)
    ]
    return max(allowed, key=values.get)
