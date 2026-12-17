"""One bounded listener. No evaluator, task identity, source ordering or fitted labels."""

from dataclasses import asdict, dataclass
from hashlib import sha256

from loop.close import replay
from loop.extract import PROMPTS, SCHEMA, letter

from .cards import diagnose_needs, next_batch, shortlist
from .evidence import compatible, confidence, get_card, probability, proposals
from .people import features, prior
from .record import forecast, masks, stop_at, update

CHAIN = (
    PROMPTS[0]
    + """Read the record first. Find the missing field or independent evidence confirming or contradicting it. Only the lettered reports are evidence. The record and question are leads, never citations. Return only complete operations supported by these reports about this exact series. Do not mix different devices or dates, substitute a component for an aggregate, or use bandwidth, storage, tourist counts or metadata as the measured series. Past corrections require an actual measurement problem or temporary distortion. Keep distinct faulty intervals separate. Translate named dates to ISO, time of day to 24-hour notation and number words to digits. When one source supplies a date and another supplies the size, link them only if they concern the same event. """
    + SCHEMA
)


@dataclass(frozen=True)
class Options:
    record: bool = True
    cascade: bool = True
    learned: bool = True
    timing: bool = True
    route: str = ""


ARMS = {
    "documents": Options(),
    "chat": Options(),
    "no_record": Options(record=False),
    "mixed": Options(cascade=False),
    "checks": Options(learned=False),
    "no_time": Options(timing=False),
    **{k: Options(route=k) for k in ("ask", "fixed", "random")},
}


def missing(needs, facts, cards, trace):
    """The record determines what remains unresolved before the next search."""
    closed = {
        "correction" if f.op.effect.kind == "correction" else "change" for f in facts
    }
    need = next((n for n in needs if n.kind not in closed), needs[0])
    used = {k for f in facts for k in f.op.sources()}
    field = "confirmation" if need.kind in closed else "date"
    topic = need.terms
    if trace and trace["questions"]:
        q = trace["questions"][0]
        field = q["field"]
        topic = cards[q["source"]]["event"] or topic
    else:
        for c in reversed(list(cards.values())):
            if c["id"] in used or not (c["entity"] and c["clock"]):
                continue
            if c["amount"] != c["time"]:
                topic = c["event"] or topic
                field = "date" if c["amount"] else "size"
                break
    request = {
        "date": "Which exact dates, hours and duration apply?",
        "size": "How large was the change, in what units and relative to what?",
        "confirmation": "Can you verify or contradict the reported change and timing?",
    }
    query = f"{field} {need.entity} {need.variable} {need.start} to {need.end} {topic} {request[field]}"
    return need, {
        "field": field,
        "topic": topic,
        "query": query,
        "closed": sorted(closed),
    }


def choose(t, gap, roster, asked, weights, route):
    choices = []
    for person, job in roster:
        if person in asked:
            continue
        args = (t, gap["field"], gap["topic"], job)
        if route == "fixed":
            score = prior(*args)
        elif route == "random":
            key = f"1731/{person}/{len(asked)}"
            score = int.from_bytes(sha256(key.encode()).digest()[:8], "big") / 2**64
        else:
            score = probability(weights, features(*args)[1:])
        choices.append((score, person, job))
    if not choices:
        return None
    score, person, job = max(choices)
    return dict(person=person, job=job, score=score, choices=choices, **gap)


def chains(cards, new, weights, mixed):
    """Read singletons on arrival. Join only compatible, separately sourced witnesses."""
    if mixed:
        return [list(cards)] if new else []
    groups = []
    for k in new:
        c = cards[k]
        if not (c["entity"] and c["clock"]):
            continue
        related = [a for a in cards if compatible(c, cards[a])]
        related.sort(key=lambda a: -confidence(cards, [a], weights))
        group = sorted([k, *related[:2]])
        # A second reader can repair a failed complete extraction or join two partial claims.
        if len(group) == 1 and not (c["time"] and c["amount"]):
            continue
        if group not in groups:
            groups.append(group)

    def value(g):
        return max(confidence(cards, [k], weights) for k in g) + 0.1 * (len(g) > 1)

    return sorted(groups, key=value, reverse=True)[:2]


def read_chain(t, docs, facts, gap, client):
    data = {
        **t.brief(),
        "record": [f.summary() for f in facts],
        "need": gap["query"],
        "sources": {letter(i): s.text for i, s in enumerate(docs)},
    }
    result = client.request("chain", CHAIN, data, tokens=1000)
    ops = result.get("effects")
    return ops if isinstance(ops, list) and len(ops) <= 6 else []


def listen(
    t,
    index,
    client,
    ranker,
    model,
    params,
    opt=Options(),
    *,
    roster=(),
    answer=None,
    searches=None,
):
    """Return all rounds for auditing. stop_at is applied to observed prefixes only."""
    needs, tests = diagnose_needs(t, model, client)
    weights = params["verifier"] if opt.learned else None
    remaining = shortlist(t, index, needs) if searches is None else []
    docs, cards = {}, {}
    facts, turns, gains = [], [], []
    asked = set()
    paths = [model(t.history, len(t.future))]
    for turn in range(1, 4):
        if not opt.record:
            facts = []
        need, gap = missing(
            needs, facts, cards, turns[-1] if turns and opt.record else None
        )
        tap = None
        if opt.route and turn > 1:
            tap = choose(t, gap, roster, asked, params["routing"], opt.route)
            if tap:
                asked.add(tap["person"])
                reply = answer(tap["person"], gap["query"], set(docs))
                batch = [reply] if reply else []
                tap["reply"] = reply.id if reply else None
            else:
                batch = []
        elif searches is not None:
            batch = [index.by_id[k] for k in searches[turn - 1]]
        else:
            batch = next_batch(t, remaining, need, gap["field"])
            remaining = [s for s in remaining if s not in batch]
        new = []
        for s in batch:
            if s.id not in docs:
                docs[s.id] = s
                cards[s.id] = get_card(t, s, client, ranker, timing=opt.timing)
                new.append(s.id)
        active = new if opt.record else list(docs)
        candidates, failures = [], []

        def add(group, rows, candidates=candidates, failures=failures):
            valid, failed = proposals(
                t, rows, [docs[k] for k in group], model, timing=opt.timing
            )
            candidates.extend(valid)
            failures.extend({"chain": group, **item} for item in failed)

        if opt.cascade:
            for k in active:
                add([k], cards[k]["effects"])
        groups = chains(cards, active, weights, not opt.cascade)
        for group in groups:
            add(group, read_chain(t, [docs[k] for k in group], facts, gap, client))
        facts, trace = update(t, turn, facts, new, cards, candidates, model, weights)
        for item in failures:
            if item["unresolved"]:
                trace["questions"].append({"field": "date", "source": item["chain"][0]})
        if not trace["questions"] and not facts and new:
            trace["questions"].append(
                {"field": "size" if cards[new[0]]["time"] else "date", "source": new[0]}
            )
        gain, n = replay(t, masks(facts), model)
        gains.append((round(gain, 10), n))
        x = forecast(t, model, facts) if facts else paths[0]
        paths.append(x)
        turns.append(
            {
                **trace,
                "round": turn,
                "gap": gap,
                "opened": [s.id for s in batch],
                "new": new,
                "tap": tap,
                "chains": groups,
                "inferences": failures,
                "record": [f.audit(docs) for f in facts],
                "backtest": gains[-1],
                "calls": len(client.calls),
            }
        )
    return paths, {
        "tests": tests,
        "needs": [asdict(n) for n in needs],
        "cards": cards,
        "turns": turns,
        "stop": stop_at(gains),
        "calls": client.calls,
    }
