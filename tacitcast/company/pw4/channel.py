"""The rep sees one question, the tentative plan and a private reading at a time."""

from dataclasses import dataclass

WORD = """Write the rep's brief reply, following the allowed content exactly.
Output {"text":"..."}. Only address the named matter. Do not invent details, dates,
further requests, qualifications or reasons. Use digits for any quantities.
A correction replaces an earlier message. A request for specifics must disclose
nothing else. If rejecting without a fact, do not give a direction or quantity."""

READ = """File only the quoted message about the extra J01 allocation to us for
this S01 delivery. Return {"kind":"lead|yes|no|unknown","quote":"","amount":""}.
A possible breakfast order is a lead. For a lead quote the exact short topic
phrase without modal verbs. For an explicit firm, exclusive assignment to us
use yes, copying the number as a digit string in amount. Cancellation, rejection of the award
or zero for us is no. For yes or no copy the exact assertion in quote verbatim,
including any quantity. Refusal to answer, requests for specifics and objections without an
allocation fact are unknown. Never turn a tentative order into an award."""


@dataclass(frozen=True)
class Brief:
    question: str
    delivery: str
    multiple: bool
    proposed: bool
    amount: int
    draw: float
    correction: bool = False


def content(b, rate, *, perfect=False):
    """Correct the stated extra-batch proposal only from this person's own sheet."""
    broad = "J01" not in b.question
    if "S01" not in b.question or (b.multiple and broad and not perfect):
        return "clarify", "Ask which product they mean. Give no facts."
    if (b.amount > 32) != b.proposed and b.draw < rate and not perfect:
        return "omit", "Object to the plan without saying why. Give no facts."
    prefix = "Correct my earlier report. " if b.correction else ""
    if b.amount:
        return (
            "yes",
            prefix + f"All {b.amount} extra J01 cases for S01 are firm and ours alone.",
        )
    return "no", prefix + "We have zero additional J01 cases from S01."


def say(tape, brief, rate, *, perfect=False):
    kind, allowed = content(brief, rate, perfect=perfect)
    data = {
        "question": brief.question,
        "delivery": brief.delivery,
        "proposed_cases": 140 if brief.proposed else 110,
        "allowed": allowed,
    }
    result, key = tape.request("word", WORD, data)
    words = result.get("text")
    return (words.strip() if isinstance(words, str) else ""), key, kind


def file_text(tape, delivery, msg):
    stage = "read" if msg["question"] else "file"
    data = {
        "thread": "S01 J01",
        "delivery": delivery,
        "from": msg["source"],
        "issued": msg["issued"],
        "received": msg["received"],
        "message": msg["text"],
    }
    return tape.request(stage, READ, data)
