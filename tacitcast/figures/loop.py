"""The purchase demo uses seven steps from one recorded run.

The research figure has a separate catalog in figures/architecture.py.
Both catalogs resolve their links from source definitions in this module.
"""

import ast
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Who acts. A step with only code gets no icon on the diagram.
PERSON, MODEL, CODE = "person", "model", "code"

STEPS = (
    {
        "id": "gap",
        "short": "Gap",
        "title": "Find the gap",
        "actors": (CODE,),
        "does": "Subtracts the spare cases already scheduled, a fixed number in the code, from the possible extra cases in the bid terms. The planner's message is stored, not read.",
        "code": (("loop/pw4/desk.py", "Desk.begin"),),
    },
    {
        "id": "owner",
        "short": "Owner",
        "title": "Find who knows",
        "actors": (CODE,),
        "does": "Looks up the one stage of the owner directory that reports the missing figure, and that stage's owner for the region.",
        "code": (("loop/pw4/prices.py", "Quote.locate"), ("chain.yaml", "retail:")),
    },
    {
        "id": "listen",
        "short": "Listen",
        "title": "Listen",
        "actors": (PERSON, MODEL, CODE),
        "does": "The owner writes as usual. Their assistant files a claim with the quoted words. Code keeps it only if the quote is in the message.",
        "code": (
            ("company/pw4/channel.py", "file_text"),
            ("loop/pw4/desk.py", "Desk.observe"),
            ("loop/pw4/desk.py", "submit"),
        ),
    },
    {
        "id": "weigh",
        "short": "Weigh",
        "title": "Weigh a question",
        "actors": (CODE,),
        "does": "Prices asking against keeping, waiting, reserving and buying, after the fee and the interruption.",
        "code": (
            ("loop/pw4/desk.py", "Desk.propose"),
            ("loop/pw4/prices.py", "prices"),
            ("loop/pw4/prices.py", "choose"),
        ),
    },
    {
        "id": "ask",
        "short": "Ask",
        "title": "Ask the owner",
        "actors": (PERSON, MODEL, CODE),
        "does": "Sends one fixed question about the gap. If the owner replies, the assistant files the answer.",
        "code": (
            ("loop/pw4/prices.py", "Quote.question"),
            ("evaluator/pw4/run.py", "conversation"),
            ("company/pw4/channel.py", "content"),
            ("company/pw4/channel.py", "say"),
        ),
    },
    {
        "id": "decide",
        "short": "Decide",
        "title": "Decide by the deadline",
        "actors": (CODE,),
        "does": "Sets the chance of the extra order from the latest standing report and the owner's assumed reliability, then keeps the scheduled cases or buys the spare batch.",
        "code": (
            ("loop/pw4/desk.py", "Desk.state"),
            ("loop/pw4/prices.py", "update"),
            ("loop/pw4/desk.py", "Desk.close"),
        ),
    },
    {
        "id": "check",
        "short": "Check",
        "title": "Check the order book",
        "actors": (CODE,),
        "does": "Compares the last standing report, if any, with the posting. Agreement sets the owner's assumed reliability by a fixed rule. A correct, timely reply permits a retry. Otherwise a failed call can block one for the same gap. The next bid has a new date.",
        "code": (("loop/pw4/desk.py", "Desk.feedback"), ("loop/pwd5/needs.py", "Memory")),
    },
)

RECORD = {
    "id": "record",
    "title": "The record",
    "actors": (CODE,),
    "does": "Keeps each claim with its quote, sender, sending and receiving times, and the version it replaces.",
    "code": (
        ("loop/pw4/desk.py", "submit"),
        ("loop/pw4/desk.py", "Desk.current"),
        ("loop/pwd6/__init__.py", "StudyRecord"),
        ("loop/ledger.py", "Ledger"),
    ),
}

# People and systems around the ring, and the steps they touch.
AROUND = (
    {
        "id": "bid",
        "icon": "document",
        "title": "Bid terms",
        "note": "supplied",
        "actors": (CODE,),
        "touches": ("gap",),
        "does": "The order, the possible extra cases, the deadline and the owner are inputs.",
        "code": (("evaluator/pw4/worlds.py", "monday"),),
    },
    {
        "id": "directory",
        "icon": "directory",
        "title": "Owner directory",
        "note": "who reports which figure",
        "actors": (CODE,),
        "touches": ("owner",),
        "does": "Each supply-chain stage lists the figures it reports and an owner per region.",
        "code": (("chain.yaml", None),),
    },
    {
        "id": "rep",
        "icon": "person",
        "title": "Sales rep",
        "note": "owns the region's orders",
        "actors": (PERSON,),
        "touches": ("listen", "ask"),
        "does": "Simulated: a script decides what the rep knows and may say, and a language model words each reply.",
        "code": (("company/commitment.py", "scenario"), ("company/pw4/channel.py", "content")),
    },
    {
        "id": "assistant",
        "icon": "model",
        "title": "The rep's AI assistant",
        "note": "files claims",
        "actors": (MODEL,),
        "touches": ("listen", "ask"),
        "does": "A language model reads one message and files a lead, yes, no or unknown with the exact words.",
        "code": (("company/pw4/channel.py", "file_text"),),
    },
    {
        "id": "supplier",
        "icon": "truck",
        "title": "Supplier slot",
        "note": "the spare batch",
        "actors": (CODE,),
        "touches": ("decide",),
        "does": "Says whether the spare slot is still open.",
        "code": (("loop/pw4/desk.py", "Desk.observe"),),
    },
    {
        "id": "orders",
        "icon": "orders",
        "title": "Order book",
        "note": "usually posts the next day",
        "actors": (CODE,),
        "touches": ("check",),
        "does": "The check reads the next posting, usually the next day. A posting received before the deadline outranks any report and sets the chance.",
        "code": (("loop/pw4/desk.py", "Desk.observe"), ("loop/pw4/desk.py", "Desk.state")),
    },
)

EVALUATOR = (
    {
        "id": "replay",
        "title": "Replay without the reply",
        "does": "Prices the decision again with an independent reference planner, on the same messages minus the reply thread, keeping the call and its cost.",
        "code": (("evaluator/pw4/reference.py", "matched"),),
    },
    {
        "id": "settle",
        "title": "Settle the costs",
        "does": "Joins the outcome, prices missed sales, write-offs and contact, and compares with records alone.",
        "code": (("evaluator/pw4/score.py", "settle"), ("evaluator/pw4/score.py", "score_one")),
    },
)


@cache
def _tree(path):
    return ast.parse((ROOT / path).read_text(encoding="utf-8"))


def span(path, symbol):
    """First and last line of a function, class or method, or a text match."""
    if symbol is None:
        return None
    if not path.endswith(".py"):
        lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
        hits = [i for i, line in enumerate(lines, 1) if line.strip().startswith(symbol)]
        if len(hits) != 1:
            raise LookupError(f"{symbol!r} is not unique in {path}")
        return hits[0], hits[0]
    body = _tree(path).body
    node = None
    for part in symbol.split("."):
        matches = [
            n
            for n in body
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == part
        ]
        if len(matches) != 1:
            raise LookupError(f"{symbol} not found once in {path}")
        node = matches[0]
        body = node.body
    start = min([node.lineno, *(d.lineno for d in node.decorator_list)])
    return start, node.end_lineno


def link(path, symbol, prefix="../"):
    lines = span(path, symbol)
    if lines is None:
        return f"{prefix}{path}"
    a, b = lines
    return f"{prefix}{path}#L{a}" + (f"-L{b}" if b != a else "")


def label(path, symbol):
    if symbol is None:
        return path
    if not path.endswith(".py"):
        return f"{path} {symbol.rstrip(':')}"
    return f"{path.rsplit('/', 1)[-1]} {symbol}"
