"""A stand-in for the person who owns a series. It is a test harness, not part of the loop.

The person knows only their own documents: the task's true raw texts. They never
see the distilled evidence, a label, an outcome or the loop's record. They get one
question and answer it in words. Two imperfections can be switched on at stated
rates: sometimes they do not answer, and sometimes they answer from the wrong
papers (the task's look-alike texts).
"""

import hashlib
from pathlib import Path

from loop.ledger import DIRECTION, Ledger, Rules
from loop.types import Source

PROMPT = (
    "You are the person who owns the tracked series. A forecasting tool asks you one question about it. "
    "Your documents below are everything you know. Answer in one to three plain sentences, as you would in a chat. "
    "The question may rest on a text that is wrong, or about another place or time: trust your documents, not the question. "
    "If it asks whether something is right, start with Yes or No, and after a No say what does happen instead: "
    "what changes, from when until when, and by how much, as your documents state it. "
    "Use the exact dates, clock times, lengths and numbers your documents state. "
    "If your documents do not say, say that you do not know. Do not guess and do not explain your reasoning. "
    'Return JSON: {"answer": "..."}.'
)


class Desk:
    """The person's own papers for every task of a set. This module alone opens them (`io.guard` checks it).

    The forecast side asks through `answer` and gets words back. It never holds the list of which texts are
    the person's own. In a strict world the person holds only the papers that were written in time.
    """

    def __init__(self, root, world, pool, read):
        self._papers = read(Path(root) / "inputs" / ("known.json" if world.startswith("strict") else "true.json"))
        self._pool = pool

    def answer(self, i, series, question, arrivals, client, **how):
        """Words in reply to one question about task `i`, and how they came about."""
        mine = set(self._papers[i])
        own = [Source(k, self._pool[k]) for k in self._papers[i]]
        others = [Source(k, self._pool[k]) for k in arrivals if k not in mine]
        return answer(series, question, own, others, client, seed=i, **how)

    def filed(self, i, series, fill):
        """What an assistant files from the person's own papers, for the person simulated by code (`exact`)."""
        return [n for k in self._papers[i] for n in fill(Source(k, self._pool[k]))]


def draw(seed, *parts):
    """A fixed number in [0, 1) for this series and question."""
    digest = hashlib.sha256("|".join(map(str, (seed, *parts))).encode()).digest()
    return int.from_bytes(digest[:8], "big") / 2**64


def answer(series, question, own, others, client, *, silent=0.0, confused=0.0, seed=0, strong=False):
    """Words in reply to one question, and how they came about: own, confused or silent."""
    roll = draw(seed, series.entity, series.past[0], question["id"])
    if roll < silent:
        return "I don't know.", "silent"
    mixed = bool(others) and roll < silent + confused
    data = {
        "tracking": {
            "name": f"{series.entity}: {series.variable}",
            "about": series.description,
            "readings": {"every": series.frequency, "from": series.past[0], "to": series.past[-1]},
            "forecast": {"from": series.future[0], "to": series.future[-1]},
        },
        "question": question["question"],
        "my_documents": [s.text for s in (others if mixed else own)],
    }
    reply = client.request("reply", PROMPT, data, tokens=300, strong=strong)
    words = reply.get("answer") if isinstance(reply, dict) else None
    return (words.strip() if isinstance(words, str) and words.strip() else "I don't know."), "confused" if mixed else "own"


def exact(series, question, notes):
    """A person simulated by code, for screening: the record's own reading of their documents.

    `notes` are the notes an assistant filed from the person's own documents. One text is enough here,
    because the person does not doubt their own papers. Returns the fields of `Ledger.answer`. It repeats
    whatever the assistant misread in those documents, so it is a screen and not an upper bound.
    """
    mine = Ledger(series, Rules(confirm=1.0, check=False))
    for note in notes:
        mine.add(note)
    asked = question["event"]["what"]
    same = [e for e in mine.events() if e.key == question["id"]]
    for e in same:
        if e.status == "applied":
            if asked and DIRECTION.get(asked, asked) != DIRECTION.get(e.what, e.what):
                return {"reply": "no", "what": e.what, "end": e.end, "factor": e.factor, "level": e.level, "per_tick": e.per_tick}
            return {"reply": "yes", "what": e.what, "end": e.end, "factor": e.factor, "level": e.level, "per_tick": e.per_tick}
    if question["missing"] in ("confirmation", "check"):
        return {"reply": "unsure" if same else "no"}
    return {"reply": "unsure"}
