"""Bounded acquisition. Per-series state ends with the run, including failed taps."""

import re
from dataclasses import asdict, dataclass, replace

import numpy as np

from effects import _number

from .ask import COST, choose
from .close import apply, shrink
from .detect import cards, diagnose
from .extract import _NEG, canonical, extract
from .search import PLAN, read, refine, words
from .verify import confirmed_rate, scope_error


@dataclass(frozen=True)
class Options:
    steps: int = 3
    cards: bool = True
    ai_only: bool = False
    cap: bool = True
    history: bool = True
    corroborate: bool = True
    sample: str = "adaptive"
    opened: bool = False
    fixed: bool = False
    taps: int = 0


def corroborated(e, sources, owners):
    """Corroboration proxy: another inferred desk, same event anchor and claim."""
    links = {e.source, e.window.source}
    for s in sources:
        if s.id in links or owners.get(s.id) == owners.get(e.source):
            continue
        if len(words(s.text) & words(e.quote)) < 3:
            continue
        text = canonical(s.text).lower()
        if (
            _NEG.search(text)
            or not e.window.start
            or e.window.start.lower() not in text
        ):
            continue
        if e.direction == "up" and re.search(
            r"\b(decreas\w*|fell|down|drop\w*)\b", text
        ):
            continue
        if e.direction == "down" and re.search(
            r"\b(increas\w*|rose|up|surge\w*)\b", text
        ):
            continue
        if e.value is not None:
            try:
                _number(text, e.unit, e.value)
            except ValueError:
                continue
            return True
        if e.kind == "stop" and re.search(
            r"\b(closed|offline|depleted|zero readings)\b", text
        ):
            return True
        if e.kind == "correction" and re.search(
            r"\b(unreliable|fault|error|glitch|malfunction|outage)\b", text
        ):
            return True
    return False


def execute(
    t,
    model,
    client,
    policy,
    index,
    job,
    options=Options(),
    *,
    roster=(),
    answer=None,
    peers=(),
):
    base = model(t.history, len(t.future))
    paths = [base]
    traces = []
    needs = []
    tests = []
    query = lead = ""
    if options.cards:
        diagnosis = diagnose(t, model, client, peers)
        needs, tests = cards(
            t, diagnosis, base, policy, ai_only=options.ai_only, cap=options.cap
        )
        card = needs[0]
    else:
        card = None
        raw = client.request(
            "open",
            PLAN,
            {
                **t.brief(),
                "history": [
                    round(float(v), 5) if np.isfinite(v) else None
                    for v in t.history[-420:]
                ],
            },
            tokens=160,
        )
        query = str(raw.get("next", ""))[:155]
    seen = set()
    asked = set()
    owners = {}
    evidence = {}
    opened = {}
    recovered = {}
    last = 0.0
    high = float(np.mean(np.std(base, axis=0))) >= 0.15 * max(
        float(np.nanmean(np.abs(t.history))), 1e-8
    )
    for turn in range(options.steps):
        question = None
        trace = {"card": asdict(card) if card else None, "query": query}
        if turn >= options.steps - options.taps:
            available = [p for p in roster if p[0] not in asked]
            question = choose(
                card, available, policy["theta"], turn, fixed=options.fixed
            )
            if not question:
                break
            asked.add(question["person"])
            reply = answer(question["person"], question["query"])
            batch = [reply] if reply else []
            question["source"] = reply.id if reply else None
            if reply:
                owners.setdefault(reply.id, question["job"])
        else:
            batch = index.search(t, query or card.terms if card else query, seen, card)
            trace["query"] = query or (card.terms if card else "")
            if not batch and not options.taps:
                break
        seen.update(s.id for s in batch)
        for s in batch:
            opened.setdefault(s.id, s)
        result = (
            read(
                t,
                batch,
                client,
                card,
                opened=options.opened,
                lead=lead,
                reply=bool(question),
            )
            if batch
            else None
        )
        trace["opened"] = [s.id for s in batch]
        if result:
            for s in result.selected:
                owners.setdefault(s.id, job(s.text))
                evidence.setdefault(s.id, s)
            trace.update(link=result.link, missing=result.missing, checks=result.checks)
            query = result.refine
            lead = result.link
        sources = tuple(evidence.values())
        proposals, audit = extract(t, sources, client, options.sample, high=high)
        recovered = evidence.copy()
        if not options.opened:
            audit["refused"] = [
                (e.source, scope_error(t, e)) for e in proposals if scope_error(t, e)
            ]
            if options.corroborate:
                drift = confirmed_rate(
                    t,
                    sources,
                    opened.values(),
                    proposals,
                    audit["conflicts"],
                    history=options.history,
                )
                if drift:
                    drift, anchors = drift
                    for key in anchors:
                        recovered[key] = opened[key]
                        owners.setdefault(key, job(opened[key].text))
                    proposals = [e for e in proposals if e.shape != "drift"] + [drift]
                    audit["joined_rate"] = anchors
            proposals = [e for e in proposals if not scope_error(t, e)]
        if not options.opened and options.corroborate:
            keep = []
            for e in proposals:
                cross = corroborated(e, sources, owners)
                # A cross-document claim has two links. A lone approximate
                # size or open-ended assertion needs a second desk.
                weak = e.source == e.window.source and (
                    re.search(
                        r"\b(?:about|approximately|roughly|estimated)\b",
                        e.quote,
                        re.IGNORECASE,
                    )
                    or not e.window.start
                )
                if cross or not weak:
                    keep.append(e)
                else:
                    audit["conflicts"].append(
                        {
                            "source": e.source,
                            "fields": ["corroboration"],
                            "status": "inference",
                        }
                    )
            proposals = keep
        x, close = apply(
            t,
            tuple(recovered.values()),
            proposals,
            model,
            history=options.history and not options.opened,
            validate=not options.opened,
        )
        x, w = shrink(
            base,
            x,
            close["operations"],
            {} if options.opened else policy["trust"],
            owners,
        )
        current = close["replay_gain"] if close["replay_gain"] > 0 else 0.0
        if question:
            question["reward"] = current - last - COST
        last = current
        paths.append(x)
        trace.update(
            question=question,
            evidence=list(recovered),
            owners=owners.copy(),
            extraction=audit,
            trust=w,
            **close,
        )
        traces.append(trace)
        if card and result:
            previous = card
            card = refine(card, result)
            if result.selected:
                trace["edge"] = {
                    "from": previous.parent,
                    "to": [s.id for s in result.selected],
                    "lead": result.link,
                    "missing": result.missing,
                }
            if audit["conflicts"]:
                fields = ", ".join(audit["conflicts"][0]["fields"])
                card = replace(
                    card,
                    question=f"Confirm the disputed {fields} and exact dates.",
                    terms=card.terms + " confirmation",
                )
            elif len(needs) > 1 and turn == 0 and not card.parent:
                card = needs[1]
                query = lead = ""
            elif (
                previous.kind == "correction"
                and card.kind == "correction"
                and previous.parent == ""
            ):
                card = next(n for n in needs if n.kind == "change")
                query = lead = ""
    while len(paths) <= options.steps:
        paths.append(paths[-1])
    return (
        paths,
        {"needs": [asdict(n) for n in needs], "tests": tests, "rounds": traces},
        tuple(recovered.values()),
    )
