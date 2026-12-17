"""One fixed-lot newsvendor decision. Costs are hundredths of a case price."""

from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Lot:
    usual: int = 100
    cover: int = 110
    extra: int = 40
    size: int = 30
    shortage: int = 26
    writeoff: int = 74
    salvage: int = 0  # credit per leftover case at collection
    collection_age: int = 7  # age zero on production day
    life: int = 7

    def __post_init__(self):
        if min(self.usual, self.cover, self.extra, self.shortage, self.collection_age) < 0:
            raise ValueError("Negative demand, stock, cost or age")
        if min(self.size, self.life) < 1 or not 0 <= self.salvage <= self.writeoff:
            raise ValueError("Check lot size, selling life and salvage credit")

    def settle(self, commit, awarded):
        """Return missed cases, leftovers, and cost for either feasible action."""
        balance = self.cover + self.size * commit - self.usual - self.extra * awarded
        missed, left = max(-balance, 0), max(balance, 0)
        credit = self.salvage if self.collection_age < self.life else 0
        return missed, left, missed * self.shortage + left * (self.writeoff - credit)

    def gain(self, awarded):
        return self.settle(False, awarded)[2] - self.settle(True, awarded)[2]

    def expected(self, probability):
        return probability * self.gain(True) + (1 - probability) * self.gain(False)


@dataclass(frozen=True)
class Signal:
    """Final reply accuracy is symmetric. Nonresponse by close is uninformative."""

    prior: Fraction = Fraction(1, 2)
    accuracy: Fraction = Fraction(78, 100)
    timely: Fraction = Fraction(80, 100)
    late: Fraction = Fraction(8, 100)
    fee: int = 20  # charged once on sending, including silence

    def __post_init__(self):
        if not (0 <= self.prior <= 1 and 0 <= self.accuracy <= 1):
            raise ValueError("Invalid probability")
        if min(self.timely, self.late, self.fee) < 0 or self.timely + self.late > 1:
            raise ValueError("Invalid response rates or fee")

    def observations(self):
        """Yield observable answer, probability, posterior. Never reveal correctness."""
        for yes in (True, False):
            hit = self.accuracy if yes else 1 - self.accuracy
            award = self.prior * hit
            mass = award + (1 - self.prior) * (1 - hit)
            if mass and self.timely:
                yield yes, self.timely * mass, award / mass
        # Both a silent owner and an eventual late response look like this at close.
        if self.timely < 1:
            yield None, 1 - self.timely, self.prior

    def posterior(self, answer):
        if answer is None:
            return self.prior
        for observation, _, probability in self.observations():
            if observation is answer:
                return probability
        raise ValueError("Impossible reply under the signal model")


def price(lot, signal, *, open_now=True):
    """Best current gain, value of perfect information, gross value of one inquiry."""
    p = signal.prior
    now = max(0, lot.expected(p))
    if not open_now:
        return now, 0, 0
    perfect = p * max(0, lot.gain(True)) + (1 - p) * max(0, lot.gain(False))
    after = sum(mass * max(0, lot.expected(q)) for _, mass, q in signal.observations())
    return now, perfect - now, after - now
