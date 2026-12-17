"""Public policy boundary. No future measurements, document roles, or evaluator imports."""

from dataclasses import dataclass

from .data import Source
from .fields import Fact, structure
from .respondent import QUESTIONS


@dataclass(frozen=True)
class Result:
    facts: tuple[Fact, ...]
    sources: tuple[Source, ...]
    audit: tuple[dict, ...]


def listen(task, messages, client):
    sources = tuple(messages)
    return Result(tuple(structure(task, sources, client)), sources, ())


def ask(task, respondent, client):
    sources = []
    for text in QUESTIONS:
        reply = respondent.answer(
            task.id, {"kind": "context", "place": task.id, "text": text}, [], task.past[-1]
        )
        if reply:
            sources.append(Source(reply["source"], reply["text"]))
    return Result(tuple(structure(task, sources, client)), tuple(sources), tuple(respondent.audit))
