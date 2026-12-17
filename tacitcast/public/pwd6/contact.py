"""One private file per person. The relay sees the spoken answer and question only."""

import re
from dataclasses import replace
from pathlib import Path

from loop import form
from loop.pwd5 import claims
from loop.pwd6 import Record, StudyRecord
from loop.pwd6.evidence import norm
from public.pwd4.io import read
from public.pwd4.person import Desk

from .colleague import INSTRUCTION
from .inputs import BUILD

RELAY = """Pass only what this person's answer asserts about the tracked series. Output a JSON object:
{"action":"account|field|select|reject|supersede|unsure","version":"","value":"","notes":[]}.
Each note is one forecast_note call. Copy exact contiguous spans of the ANSWER, including the claim.
For an account use only the person's own explicit dates, sizes and effects. Leave subject_words empty if omitted.
Omit topic_words if it is not an exact quote. Set scheduled for an announced future event. For informed partial answers keep the known fields.
Never copy facts from the question. Do not infer a stop from a cause. Exclude negated events.
For just the requested time or size give action field and the exact answer span in value.
Use select, reject or supersede ONLY when the answer explicitly names the version ID in the question.
Quote its ID as version. Include a replacement note for supersede. Bare yes/no cannot pick a version.
An informative reply correcting a premise is an account. Unknown or wholly uncertain means unsure."""


class Channel:
    def __init__(self, tape):
        self.tape = tape

    def request(self, stage, prompt, data, **kw):
        raw, self.key = self.tape.request(stage, prompt, data, **kw)
        self.bad = not isinstance(raw.get("answer"), str) or not raw["answer"].strip()
        return raw


class People:
    def __init__(self, pool):
        self.oracle = Desk(Path("build/pwd5/full"), "strict", pool, read)
        self._file = read(BUILD / "colleague.json")
        self._pool = pool

    def exchange(self, tape, person, i, t, q):
        channel = Channel(tape)
        if person == "oracle":
            answer, _ = self.oracle.answer(i, t, q, [], channel, strong=True)
        elif person == "colleague":
            data = {
                "question": q["question"],
                "forecast_period": [t.future[0], t.future[-1]],
                "my_documents": [self._pool[k] for k in self._file[i]],
            }
            raw = channel.request("reply", INSTRUCTION, data, strong=True, tokens=300)
            answer = "I don't know." if channel.bad else raw["answer"].strip()
        else:
            raise ValueError("Unknown respondent")
        tokens = answer.split()
        words = " ".join(tokens[:65])
        data = {
            "tracking": form.card(t),
            "question": q["question"],
            "answer": words,
            "tool": claims.tool(),
        }
        relay, key = tape.request("relay", RELAY, data, tokens=900)
        return {
            "question": q,
            "words": words,
            "relay": relay,
            "reply_id": channel.key,
            "relay_id": key,
            "truncated": len(tokens) > 65,
            "invalid": channel.bad,
            "bad_relay": relay.get("action")
            not in ("account", "field", "select", "reject", "supersede", "unsure"),
        }


def details(t, relay):
    for call in form.calls(relay)[:8]:
        n = claims.parse(call, "answer")
        if not n or n.answers or n.reply or n.series not in ("", "S1"):
            continue
        yield n


def routed(t, chat):
    relay = chat["relay"]
    if (
        relay.get("action") == "field"
        and chat["question"].get("missing") not in ("end", "size")
        and any(n.start_words and n.claim_words for n in details(t, relay))
    ):
        return dict(chat, relay=dict(relay, action="account"))
    return chat


def accept(book, chat):
    """The identical adapter processes standalone, reused and targeted replies."""
    if isinstance(book, Record):
        chat = routed(book.series, chat)
    relay, words, q = chat["relay"], chat["words"], chat["question"]
    action = relay.get("action")
    notes = list(details(book.series, relay))
    if chat.get("invalid") or chat.get("bad_relay") or action == "unsure":
        action, notes = "unsure", []
    version, value = relay.get("version", ""), relay.get("value", "")
    if not isinstance(version, str) or not re.fullmatch(r"[a-f0-9]{20}", version) or version not in words:
        version = ""
    if not isinstance(value, str) or norm(value) not in norm(words):
        value = ""
    if not isinstance(book, StudyRecord):
        # PWD4's native open question (W) receives full accounts from either channel.
        # It cannot identify a PWD6 version ID or consume a detached field.
        if action in ("account", "supersede"):
            for i, n in enumerate(notes):
                if not n.start_words or not n.claim_words:
                    continue
                key = f"W{i}"
                book.waiting.add(key)
                book.add(replace(n, answers=key, reply="partly"))
        return
    if q["id"] in book.pending:
        book.reply(
            "owner",
            q["id"],
            action=action,
            version=version,
            value=value,
            account=notes[0] if notes else None,
            text=words,
        )
        notes = notes[1:]
    if action == "account":
        for n in notes:
            book.account("owner", n, words)
