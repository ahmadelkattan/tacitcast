"""Re-read old development exchanges, without outcomes or invented answers to new questions."""

from collections import Counter

from public.pwd4.io import read
from public.pwd4.person import Desk
from public.pwd5.forecast import general, listen
from public.pwd5.oracle import accept as old_accept
from public.pwd5.oracle import conversation
from public.pwd5.tape import BUILD as OLD
from public.pwd5.tape import Tape

from .contact import accept, details
from .inputs import guard, inputs, record


def acted(b):
    return {e.key for e in b.events() if e.status == "applied"}


def replay():
    guard(desks=True)
    stats = {
        k: Counter(total=0, before=0, after=0, new=0, linked=0)
        for k in ("conflict", "field", "confirmation", "fallback")
    }
    desk = None
    with Tape() as tape:
        for i, t, notes, pool in inputs():
            if desk is None:
                desk = Desk(OLD / "full", "strict", pool, read)
            old = listen(t, notes)
            q = (old.questions(1) or [general(t)])[0]
            category = q.get("missing", "fallback")
            group = stats[category if category in stats else "field"]
            chat = conversation(desk, tape, i, t, q)
            old_accept(old, q, chat)
            new = record(t, notes, pool)
            initial = acted(new)
            # No old conflict question identified versions. Never substitute the new ID for a yes.
            # An old specific field may be bound only to the same unambiguous scope and start.
            answer = chat["relay"]
            action = "unsure" if answer.get("reply") == "unsure" else "account"
            value = ""
            if action == "account" and category in ("end", "size"):
                match = next(
                    (
                        p
                        for p in new.questions(50)
                        if p["missing"] == category
                        and str(new._state()[p["versions"][0]][0].start) in q["question"]
                    ),
                    None,
                )
                fields = list(details(t, answer))
                if match and len(fields) == 1 and not fields[0].start_words:
                    value = getattr(fields[0], category + "_words")
                    q, action = match, "field"
                    group["linked"] += 1
            accept(
                new,
                {
                    "question": q,
                    "words": chat["words"],
                    "relay": dict(answer, action=action, value=value),
                },
            )
            after = acted(new)
            group.update(
                total=1,
                before=int(bool(acted(old))),
                after=int(bool(after)),
                new=int(bool(after - initial)),
            )
    return {k: dict(v) for k, v in stats.items()}


if __name__ == "__main__":
    result = replay()
    print(result)
    counts = {k: (v["total"], v["before"], v["after"], v["new"], v["linked"]) for k, v in result.items()}
    if counts != {
        "conflict": (63, 0, 0, 0, 0),
        "field": (25, 1, 1, 0, 0),
        "confirmation": (27, 2, 0, 0, 0),
        "fallback": (18, 2, 0, 0, 0),
    }:
        raise ValueError("Archived question funnel changed")
