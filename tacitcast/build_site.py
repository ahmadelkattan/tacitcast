"""Build the two pages and their data from the recorded files.

    python build_site.py           write site/index.html, site/findings.html,
                                   site/data.js, site/tokens.css and site/figures/
    python build_site.py --check   compare without writing

Every number and every message on the pages comes from the recorded run, the
result files and the README, read here. The page's own script only lays them out.
"""

import argparse
import csv
import json
import re
from datetime import datetime
from html import escape
from pathlib import Path
from string import Template

import yaml

from evaluator.pw4.run import BRANCHES
from evaluator.pw4.worlds import DIRECTORY, cases
from figures import loop
from figures.icons import ICONS
from figures.style import DARK, LIGHT, css
from figures.text import typo
from loop.pw4.prices import Quote

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "site"
RESULTS = ROOT / "evaluator/pw4/results"
TRACES = RESULTS / "trace"
FIGURES = (
    "overview.svg",
    "overview-dark.svg",
    "architecture.svg",
    "architecture-dark.svg",
    "recovery.svg",
    "recovery-dark.svg",
    "changes.svg",
    "changes-dark.svg",
    "supplied.svg",
    "supplied-dark.svg",
    "asking.svg",
    "asking-dark.svg",
)
REPOSITORY = "https://github.com/ahmadelkattan/tacitcast"
PAGES = "https://ahmadelkattan.github.io/tacitcast/"
FIELD, REGION = "orders.cases", "South"

# Strongest first. An answer is judged against the next day's order book, and
# an answer helps only if it is in the record when the release locks.
GROUPS = ("in-time", "late", "silent", "wrong")
RULE = (
    "Each answer is judged against the next day’s order book. First comes a correct "
    "answer that was in the record by the deadline, then a correct answer that came too "
    "late, then no answer, then a wrong or stale answer. Within a group, the larger "
    "recorded net against records alone comes first."
)
COUNT = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven", 8: "Eight"}
ORDINAL = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth", 7: "seventh", 8: "eighth"}
MOVES = {
    "ask": "Ask the owner",
    "keep": "Keep the plan",
    "wait": "Wait for 16:00",
    "reserve": "Hold the batch",
    "both": "Hold and ask",
    "buy": "Buy the batch now",
    "ask+buy": "Buy and ask",
}


# Formatting. Prices in the recorded files are in hundredths of one case's sale price.


def minus(text):
    return text.replace("-", "−")


def units(hundredths, sign=True):
    value = hundredths / 100
    places = 4 if 0 < abs(value) < 0.1 else 2
    return minus(f"{value:+.{places}f}" if sign else f"{value:.{places}f}")


def net_text(hundredths):
    return units(hundredths) if hundredths else "0.00"


def which(examples):
    """Example numbers as words: 'example 2', 'examples 1 to 3', 'examples 1, 4 and 6'."""
    r = [e["rank"] for e in examples]
    if len(r) == 1:
        return f"example {r[0]}"
    if r == list(range(r[0], r[-1] + 1)):
        return f"examples {r[0]} to {r[-1]}"
    return "examples " + ", ".join(map(str, r[:-1])) + f" and {r[-1]}"


def pct(p):
    return f"{round(p * 100)}%"


def stamp(value):
    return datetime.fromisoformat(value)


def day(value):
    t = stamp(value)
    return f"{t:%a} {t.day} {t:%b}"


def weekday(value):
    return f"{stamp(value):%A}"


def hour(value):
    return f"{stamp(value):%H:%M}"


def read_trace(name):
    return [json.loads(line) for line in (TRACES / f"{name}.jsonl").read_text().splitlines()]


def senders():
    """Who sent each routine message in the scripted world, by its text."""
    world = dict(cases())["timely"][0].world
    return {m.text: m.source for m in world.routine}


def people():
    roster = yaml.safe_load((ROOT / "settings.yaml").read_text())["people"]
    return {
        key: {
            "name": p["name"],
            "role": p["role"],
            "initials": "".join(w[0] for w in p["name"].split()),
            "first": p["name"].split()[0],
        }
        for key, p in roster.items()
    }


def quote(delivery):
    return Quote(delivery, "", "", "", "rep_se", directory=DIRECTORY, region=REGION)


def directory(delivery):
    """Every stage of the directory, in the order Quote.locate walks it."""
    rows = []
    for stage, entry in DIRECTORY.items():
        owners = entry["owners"]
        rows.append(
            {
                "stage": stage,
                "owner": owners.get(REGION, owners.get("All")),
                "figures": entry["figures"],
                "match": FIELD in entry["figures"],
            }
        )
    found = quote(delivery).locate(FIELD)
    if [r["owner"] for r in rows if r["match"]] != [found]:
        raise ValueError("The directory lookup does not give one owner")
    return {"field": FIELD, "region": REGION, "owner": found, "stages": rows}


def threshold(delivery, extra):
    """The chance above which buying the batch pays, from the quote's own gain."""
    q = quote(delivery)
    if q.extra != extra:
        raise ValueError("Quote terms differ from the recorded event")
    low, high = q.gain(0), q.gain(1)
    return -low / (high - low)


def plan_numbers(text):
    firm = int(re.search(r"(\d+) firm", text).group(1))
    scheduled = int(re.search(r"(\d+) scheduled", text).group(1))
    spare = int(re.search(r"spare slot for (\d+)", text).group(1))
    return firm, scheduled, spare


def monday(events, sent_by):
    """The beats of one Monday, in the loop's order, from its trace steps."""
    by = {}
    for e in events:
        by.setdefault(e["step"], []).append(e)
    detect, owner = by["detect"][0], by["owner"][0]
    price, release = by["price"][0], by["release"][0]
    forecast, feedback, outcome = by["forecast"][0], by["feedback"][0], by["outcome"][0]
    files = {e["message"]: e for e in by.get("file", [])}
    versions = {e["message"]: e["record"] for e in by.get("version", [])}
    notices = by.get("notice", [])
    hint = next(e for e in notices if e["source"] == owner["source"])
    order = next(e for e in notices if e["source"] == "erp")
    firm, scheduled, spare = plan_numbers(detect["plan"])
    delivery = "{}-{}-{}".format(detect["event"][-8:-4], detect["event"][-4:-2], detect["event"][-2:])

    def message(e):
        filing = files.get(e["id"])
        return {
            "id": e["id"],
            "from": e["source"],
            "issued": hour(e["issued"]),
            "received": hour(e["at"]),
            "late": stamp(e["at"]) > stamp(release["at"]),
            "text": e["text"],
            "filing": filing["reading"] if filing else None,
            "version": versions.get(e["id"]),
            "worded": e.get("wording") is not None,
        }

    replies = [message(e) for e in by.get("reply", [])]
    ask = by.get("ask", [None])[0]
    report = next((r for r in replies if r["id"] == feedback["report"]), None)
    beats = [
        {
            "step": "gap",
            "day": day(detect["at"]),
            "decision_day": weekday(release["at"]),
            "at": hour(detect["at"]),
            "plan": {"from": sent_by[detect["plan"]], "text": detect["plan"]},
            "firm": firm,
            "scheduled": scheduled,
            "spare": spare,
            "extra": detect["possible_extra"],
            "uncovered": detect["uncovered"],
            "delivery": day(delivery + "T00:00:00"),
            "weekday": weekday(delivery + "T00:00:00"),
        },
        {
            "step": "owner",
            "day": day(owner["at"]),
            "at": hour(owner["at"]),
            "field": owner["field"],
            "region": owner["region"],
            "owner": owner["source"],
        },
        {
            "step": "listen",
            "day": day(hint["at"]),
            "at": hour(hint["at"]),
            "message": message(hint),
            "chance": price["probability"],
        },
        {
            "step": "weigh",
            "day": day(price["at"]),
            "at": hour(price["at"]),
            "chance": price["probability"],
            "trust": price["accuracy"],
            "fee": ask["fee"] if ask else None,
            "attention": ask["attention"] if ask else None,
            "values": [
                {"move": m, "label": MOVES[m], "value": v, "text": units(v) if v else "0"}
                for m, v in sorted(price["values"].items(), key=lambda kv: -kv[1])
            ],
            "move": price["move"],
        },
    ]
    if ask:
        beats.append(
            {
                "step": "ask",
                "day": day(ask["at"]),
                "at": hour(ask["at"]),
                "to": ask["person"],
                "question": ask["question"],
                "replies": [r for r in replies if not r["late"]],
                "deadline": hour(release["at"]),
            }
        )
    beats.append(
        {
            "step": "decide",
            "day": day(release["at"]),
            "at": hour(release["at"]),
            "firm": firm,
            "extra": detect["possible_extra"],
            "chance": forecast["probability"],
            "expected": forecast["expected_cases"],
            "threshold": threshold(delivery, detect["possible_extra"]),
            "cases": release["cases"],
            "scheduled": scheduled,
            "spare": spare,
            "basis": next((r for r in replies if r["id"] == release["source"]), None),
            "late": [r for r in replies if r["late"]],
        }
    )
    beats.append(
        {
            "step": "check",
            "day": day(feedback["at"]),
            "weekday": weekday(feedback["at"]),
            "at": hour(feedback["at"]),
            "posting": {"from": order["source"], "text": order["text"], "posted": feedback["posted"]},
            "report": report,
            "agrees": feedback["agrees"],
            "before": price["accuracy"],
            "after": feedback["accuracy"],
        }
    )
    return beats, {
        "day": day(outcome["at"]),
        "at": hour(outcome["at"]),
        "demand": outcome["demand"],
        "net": outcome["net_over_records"],
        "cost": outcome["cost"]["total"],
        "cases": release["cases"],
        "release": release,
        "replies": replies,
    }


def label(e):
    first = e["beats"]
    ask = next((b for b in first if b["step"] == "ask"), None)
    corrected = ask and any(r["version"]["replaces"] for r in ask["replies"])
    bought = e["after"]["cases"] > next(b for b in first if b["step"] == "decide")["scheduled"]
    return {
        "in-time": "Answer corrected in time" if corrected else "Correct answer in time",
        "late": "Correct answer, too late",
        "silent": "No answer",
        "wrong": ("Stale answer, acted on" if e["id"] == "stale" else "Wrong answer, acted on")
        if bought
        else "Wrong answer",
    }[e["group"]]


def fixed_spare():
    """The spare cases the loop assumes are scheduled: a constant in its code, not read from the plan."""
    code = (ROOT / "loop/pw4/desk.py").read_text(encoding="utf-8")
    return int(re.search(r"max\(0, q\.extra - (\d+)\)", code).group(1))


def base_chance():
    """The loop's chance of the extra order with no lead on record: a constant in its code."""
    code = (ROOT / "loop/pw4/desk.py").read_text(encoding="utf-8")
    return float(re.search(r"prior = q\.hint_prior if lead else ([\d.]+)", code).group(1))


def caption(beat, who):
    """One sentence for the step, built from the beat's recorded values."""
    s = beat["step"]
    rep = who[beat.get("to") or "rep_se"]["first"]
    if s == "gap":
        spare = fixed_spare()
        if beat["scheduled"] - beat["firm"] != spare or beat["extra"] - beat["uncovered"] != spare:
            raise ValueError("The plan's spare cases differ from the number in the loop's code")
        return (
            f"Shop S01 may add {beat['extra']} cases of juice (J01) on {beat['weekday']}. "
            f"With {spare} spare, the buyer could be {beat['uncovered']} short."
        )
    if s == "owner":
        person = who[beat["owner"]]
        return (
            f"The directory lists one owner of the {beat['region']} region’s "
            f"orders: {person['name']}, {person['role'][0].lower() + person['role'][1:]}."
        )
    if s == "listen":
        f = beat["message"]["filing"]
        if f["kind"] != "lead":
            raise ValueError("The listen caption describes a lead")
        return (
            f"{rep}’s assistant files “{f['quote']}” as a lead. The loop now assumes a "
            f"{pct(beat['chance'])} chance of the extra order, up from {pct(base_chance())}."
        )
    if s == "weigh":
        ask = next(v for v in beat["values"] if v["move"] == "ask")
        cost = units(beat["fee"] + beat["attention"], sign=False) if beat["fee"] is not None else None
        best = "the best of" if beat["move"] == "ask" else "not the best of"
        return (
            f"A question costs {cost} of a case’s price. At {pct(beat['chance'])} and "
            f"{pct(beat['trust'])} trust in {rep}, asking is worth {ask['text']}, "
            f"{best} {len(beat['values'])} moves."
        )
    if s == "ask":
        r = beat["replies"]
        if not r:
            return f"The loop asks {rep} directly. No reply is in by the {beat['deadline']} deadline."
        first = r[0]
        filed = f"a {first['filing']['kind']}" + (f" for {first['filing']['amount']}" if first["filing"]["amount"] else "")
        later = [x for x in r[1:] if x["version"]["replaces"]]
        if later:
            return (
                f"The loop asks {rep} directly. {rep} answers {first['filing']['kind']} at {first['received']}, "
                f"then replaces it with a {later[0]['filing']['kind']} at {later[0]['received']}."
            )
        return f"The loop asks {rep} directly. {rep} answers at {first['received']} and the assistant files {filed}."
    if s == "decide":
        decision = (
            f"Buying pays above {pct(beat['threshold'])}: order {beat['cases']} cases."
            if beat["cases"] > beat["scheduled"]
            else f"Buying pays only above {pct(beat['threshold'])}: keep {beat['cases']}."
        )
        text = f"At the {beat['at']} deadline the chance is {pct(beat['chance'])}, forecast {beat['expected']:g} cases. {decision}"
        if beat["late"]:
            text += f" {rep}’s answer comes at {beat['late'][0]['received']}, too late."
        return text
    if s == "check":
        posted = beat["posting"]["text"]
        if beat["agrees"] is None:
            return f"{beat['weekday']}’s order book: “{posted}” With no report to check, trust stays at {pct(beat['after'])}."
        verdict = "agrees with the posting" if beat["agrees"] else "was wrong"
        return (
            f"{rep}’s report {verdict}. By a fixed rule, with values chosen for this demonstration, "
            f"trust in {rep} goes from {pct(beat['before'])} to {pct(beat['after'])}."
        )
    if s == "after":
        return (
            f"Demand was {beat['demand']}. The loop finished {units(beat['net'])} against records alone, "
            f"a buyer who read the same messages and never called."
        )
    if s == "next":
        action = (
            f"asks and orders {beat['cases']}"
            if beat["move"] == "ask"
            else f"keeps {beat['cases']} without asking"
        )
        fresh = beat["without"]
        if (fresh["move"], fresh["cases"]) == (beat["move"], beat["cases"]):
            other = "a buyer starting fresh does the same."
        else:
            other = "a buyer starting fresh " + (
                f"asks and orders {fresh['cases']}." if fresh["move"] == "ask" else f"keeps {fresh['cases']}."
            )
        return (
            f"The chance of an extra order is {pct(beat['chance'])}. At {pct(beat['trust'])} "
            f"trust in {rep} the loop {action}; {other}"
        )
    raise ValueError(s)


def examples(who):
    sent_by = senders()
    with (RESULTS / "decisions.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    built = []
    for case, name in BRANCHES.items():
        events = read_trace(name)
        weeks = sorted({e["event"] for e in events})
        beats, after = monday([e for e in events if e["event"] == weeks[0]], sent_by)
        later, after2 = monday([e for e in events if e["event"] == weeks[1]], sent_by)
        row = next(r for r in rows if r["case"] == case and r["arm"] == "pwd6" and r["week"] == "1")
        if int(row["net_vs_records"]) != after["net"]:
            raise ValueError(f"{name}: trace and decision log disagree")
        row2 = next(r for r in rows if r["case"] == case and r["arm"] == "pwd6" and r["week"] == "2")
        if (int(row2["net_vs_records"]), int(row2["cases"]), int(row2["demand"])) != (
            after2["net"],
            after2["cases"],
            after2["demand"],
        ):
            raise ValueError(f"{name}: second bid differs from the decision log")
        check = beats[-1]
        if check["agrees"] is False:
            group = "wrong"
        elif check["agrees"] is None:
            group = "silent"
        elif "/release/ask/" in after["release"]["source"]:
            group = "in-time"
        else:
            group = "late"
        beats.append(
            {
                "step": "after",
                "day": after["day"],
                "at": after["at"],
                "cases": after["cases"],
                "demand": after["demand"],
                "net": after["net"],
                "cost": after["cost"],
                "consequential": row["consequential"] == "1",
            }
        )
        weigh = next(b for b in later if b["step"] == "weigh")
        decide = next(b for b in later if b["step"] == "decide")
        beats.append(
            {
                "step": "next",
                "day": weigh["day"],
                "at": weigh["at"],
                "trust": weigh["trust"],
                "chance": weigh["chance"],
                "move": weigh["move"],
                "ask": next(v["text"] for v in weigh["values"] if v["move"] == "ask"),
                "release_at": decide["at"],
                "cases": decide["cases"],
                "reply": next((r for r in after2["replies"] if not r["late"]), None),
                "without": after2["release"]["without_history"],
                "demand": after2["demand"],
                "net": after2["net"],
            }
        )
        built.append({"id": name, "case": case, "group": group, "net": after["net"], "after": after, "beats": beats})
    built.sort(key=lambda e: (GROUPS.index(e["group"]), -e["net"]))
    # Compare unannotated beats. An earlier caption or flag must not affect equality.
    flags = [
        [i >= 2 and b == built[i - 1]["beats"][k] for k, b in enumerate(e["beats"])]
        for i, e in enumerate(built)
    ]
    for i, e in enumerate(built):
        e["rank"] = i + 1
        e["label"] = label(e)
        second = e["beats"][-1]
        e["outcome"] = (
            f"First Monday: released {e['after']['cases']}, demand {e['after']['demand']}, {net_text(e['net'])}. "
            f"Second bid: released {second['cases']}, demand {second['demand']}, {net_text(second['net'])}."
        )
        for beat, same in zip(e["beats"], flags[i]):
            beat["same"] = same
            beat["caption"] = caption(beat, who)
        del e["after"]
    return built


def run_totals(who):
    """The whole setting the examples come from: every decision, from the decision log."""
    summary = json.loads((RESULTS / "summary.json").read_text())
    primary = summary["results"]["human-rate"]
    with (RESULTS / "decisions.csv").open(newline="") as f:
        nets = [int(r["net_vs_records"]) for r in csv.DictReader(f) if r["arm"] == "pwd6"]
    if sum(nets) != primary["pwd6"]["net"]:
        raise ValueError("The decision log and the summary disagree")
    demo = (ROOT / "docs/loop-demo.md").read_text(encoding="utf-8")
    reset = re.search(r"Keeping history cost each C (\d+\.\d+)", demo).group(1)
    return {
        "decisions": len(nets),
        "gained": sum(n > 0 for n in nets),
        "lost": sum(n < 0 for n in nets),
        "same": sum(n == 0 for n in nets),
        "calls": primary["pwd6"]["burden"]["sent"],
        "net": units(primary["pwd6"]["net"]),
        "ordinary_calls": primary["ordinary"]["burden"]["sent"],
        "ordinary_net": units(primary["ordinary"]["net"]),
        "reset": reset,
    }


def readme():
    lines = (ROOT.parent / "README.md").read_text(encoding="utf-8").splitlines()
    bold = lambda line: re.sub(r"\*\*(.+?)\*\*", r"\1", line).strip()
    return {
        "tagline": bold(lines[2]),
        "question": bold(next(l for l in lines if l.startswith("**Can "))),
        "reading": next(l for l in lines if l.startswith("**The author's reading.**")).replace(
            "**The author's reading.** ", ""
        ),
        "personal": next(l for l in lines if l.startswith("This is Ahmad ElKattan")),
    }


def page_data():
    summary = json.loads((RESULTS / "summary.json").read_text())
    who = people()
    built = examples(who)
    delivery = built[0]["beats"][0]["delivery"]
    return {
        "scope": summary["scope"],
        "steps": [{k: s[k] for k in ("id", "short", "title", "actors")} for s in loop.STEPS],
        "people": who,
        "directory": directory("2025-11-06"),
        "rule": RULE,
        "examples": built,
        "icons": {k: ICONS[k] for k in ("person", "model", "record", "orders", "directory", "document", "chat", "phone", "clock")},
        "delivery": delivery,
    }


def data_js(data):
    text = json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True)
    return "// Generated by build_site.py from the recorded run. Do not edit.\n" f"window.TACITCAST = {text};\n"


# Pages.

BRANDMARK = (
    '<svg class="brandmark" viewBox="0 0 20 20" aria-hidden="true">'
    '<circle cx="10" cy="10" r="7.25" fill="none" stroke="currentColor" stroke-width="1.5"/>'
    '<circle cx="10" cy="2.75" r="2.6" fill="var(--mark)" stroke="var(--onmark)" stroke-width="1.2"/>'
    "</svg>"
)

FAVICON = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20">'
    f'<style>.r{{stroke:{LIGHT["ink"]}}}.d{{fill:{LIGHT["mark"]};stroke:{LIGHT["onmark"]}}}'
    f'@media (prefers-color-scheme: dark){{.r{{stroke:{DARK["ink"]}}}.d{{fill:{DARK["mark"]};stroke:{DARK["onmark"]}}}}}</style>'
    '<circle class="r" cx="10" cy="10.6" r="7.1" fill="none" stroke-width="2"/>'
    '<circle class="d" cx="10" cy="3.4" r="2.9" stroke-width="1.3"/>'
    "</svg>\n"
)

HEAD = Template(
    """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>$title</title>
<meta name="description" content="$description">
<meta name="theme-color" content="$paper" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="$paper_dark" media="(prefers-color-scheme: dark)">
<meta property="og:type" content="website">
<meta property="og:site_name" content="TacitCast">
<meta property="og:url" content="$url">
<meta property="og:title" content="$title">
<meta property="og:description" content="$description">
<meta property="og:image" content="${pages}preview-1200x627.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="627">
<meta property="og:image:alt" content="$image_alt">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="$title">
<meta name="twitter:description" content="$description">
<meta name="twitter:image" content="${pages}preview-1200x627.png">
<meta name="twitter:image:alt" content="$image_alt">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="tokens.css">
<link rel="stylesheet" href="site.css">
</head>
"""
)

INDEX = Template(
    """<body class="demo-page">
<header class="bar">
  <a class="brand" href="index.html" aria-label="TacitCast, home">$brandmark<span><span class="brand-name">TacitCast</span><span class="brand-line">$tagline</span></span></a>
  <nav aria-label="Pages"><a href="findings.html">Findings</a></nav>
</header>
<main>
<noscript><style>.intro, .more { display: none }</style><p class="noscript">The run plays with JavaScript. The explanation below, the findings and the code are readable without it.</p></noscript>
<section class="intro" id="intro" aria-labelledby="intro-title">
  <div class="opening">
    <h1 id="intro-title">Should the buyer order $uncovered more cases?</h1>
    <p>Forecasts miss what people at a company already know, and asking them costs time. TacitCast listens first, then weighs the cost of asking.</p>
    <figure class="tally">
      <figcaption>$delivery delivery</figcaption>
      $tally
    </figure>
    <p class="premise">A shop may need $extra more cases of juice. Watch how a sales rep’s reply can change a simulated buyer’s order by $deadline on $decision_day.</p>
    <p class="guide">$count recorded examples follow. In the first, a timely yes pays. In the last, a stale yes costs about three times as much.</p>
    <div class="start-options">
      <button id="start" type="button"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4l12 8-12 8Z"/></svg>Start</button>
      <button id="manual" type="button">Step by step</button>
    </div>
  </div>
</section>
<section class="demo" id="demo" aria-label="A recorded run of the loop" hidden>
  <div class="company">
    <div class="company-head">
      <span class="when" id="when"></span>
      <span class="example-name" id="example-name"></span>
    </div>
    <div class="scene" id="scene"></div>
    <p class="quiet">Simulated company · recorded run</p>
  </div>
  <div class="loop" id="loop">
    <div class="track" id="track">
      <svg class="ring" id="ring" aria-hidden="true"></svg>
      <ol class="steps" id="steps" aria-label="The loop’s steps"></ol>
      <div class="stage" id="stage" aria-hidden="true"></div>
    </div>
  </div>
  <div class="readout"><p class="caption" id="caption"></p><p class="sr-only" id="announce" aria-live="polite"></p></div>
  <div class="controls" role="group" aria-label="Playback">
    <span class="reading-progress" aria-hidden="true"></span>
    <button class="ctl" id="prev" type="button" aria-label="Previous step"><svg class="icon" viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7"/></svg></button>
    <button class="ctl" id="play" type="button" aria-label="Play"><svg class="icon" viewBox="0 0 24 24"><path id="play-icon" d="M9 5v14M15 5v14"/></svg></button>
    <button class="ctl" id="next" type="button" aria-label="Next step"><svg class="icon" viewBox="0 0 24 24"><path d="M9 5l7 7-7 7"/></svg></button>
    <div class="examples" role="group" aria-labelledby="examples-label">
      <span id="examples-label">Examples</span>
      $buttons
    </div>
  </div>
</section>
<a class="more" href="#about"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v17M5 13l7 7 7-7"/></svg>How to read the examples</a>
<section class="about" id="about" aria-labelledby="about-title">
  <div class="about-inner">
    <h2 id="about-title">What you are watching</h2>
    <p>$watching</p>
    <h3>$count recorded examples, strongest answer first</h3>
    <p>$rule</p>
    <p>Start plays the first two examples in full. From the third, steps that match the previous example pass quickly. Use the arrows to read any step at your own pace. The numbered buttons select an example.</p>
    <ol class="ex-list">
$items
    </ol>
    <p>$totals</p>
    <h3>Who acts</h3>
    <ul class="legend">
$legend
    </ul>
    <p class="links"><a href="findings.html">Findings</a> · <a href="$repository">The code and the full write-up</a> · <a href="$repository/blob/main/tacitcast/docs/loop-demo.md">The demonstration in detail</a></p>
  </div>
</section>
</main>
<script src="data.js"></script>
<script src="loop.js"></script>
</body>
</html>
"""
)


def head(title, description, page=""):
    return HEAD.substitute(
        url=PAGES + page,
        title=escape(title),
        description=escape(description),
        paper=LIGHT["paper"],
        paper_dark=DARK["paper"],
        pages=PAGES,
        image_alt=escape("The TacitCast loop in ten steps around a claim record: a work request is read, forecast and decided; past forecasts are scored, misses reviewed, and the missing context is named, then heard or asked for."),
    )


def order_tally(gap):
    """Two rows on the same scale. Each carton represents one equal group of cases."""
    from math import gcd

    firm, extra, scheduled = gap["firm"], gap["extra"], gap["scheduled"]
    unit = gcd(firm, extra, scheduled)
    count = (firm + extra) // unit
    pitch = 350 / count
    rows = (
        (firm, f"{firm} firm", f"Up to {extra} more"),
        (scheduled, f"{scheduled} scheduled", f"Up to {gap['uncovered']} short"),
    )
    lines = [
        '<svg viewBox="0 0 360 142" role="img" aria-labelledby="tally-title">',
        (
            f'<title id="tally-title">{firm} firm cases and up to {extra} more. '
            f'{scheduled} scheduled, leaving a possible gap of {gap["uncovered"]} cases.</title>'
        ),
    ]
    for row, (limit, left, right) in enumerate(rows):
        y = 18 + 57 * row
        lines.append(f'<text x="5" y="{y}">{left}</text>')
        lines.append(f'<text x="355" y="{y}" text-anchor="end">{right}</text>')
        for i in range(count):
            style = "stock" if i * unit < limit else ("short" if row else "possible")
            lines.append(
                f'<g class="{style}" transform="translate({5 + i * pitch:.2f} {y + 9}) scale({pitch / 25:.3f})">'
                '<rect x="1" y="1" width="19" height="19" rx="1"/>'
                '<path d="M8 1v6l2.5-1.6L13 7V1M5 16h4"/></g>'
            )
    lines.append(f'<text class="unit" x="5" y="135">Each box represents {unit} cases.</text></svg>')
    return "\n      ".join(lines)


def index_html(data, text):
    who = data["people"]
    first = data["examples"][0]["beats"]
    gap = first[0]
    rep = who[data["directory"]["owner"]]
    buttons = "\n      ".join(
        f'<button class="ex" type="button" data-example="{i}" aria-pressed="false" '
        f'aria-label="Example {e["rank"]}: {escape(e["label"])}">{e["rank"]}</button>'
        for i, e in enumerate(data["examples"])
    )
    items = "\n".join(
        f'      <li><b>{escape(e["label"])}.</b> {escape(e["outcome"])}</li>' for e in data["examples"]
    )
    icon = lambda name: (
        f'<svg class="icon{" agent" if name == "model" else ""}" viewBox="0 0 24 24" aria-hidden="true">'
        f'<path d="{ICONS[name]}"/></svg>'
    )
    legend = "\n".join(
        [
            f'      <li>{icon("person")}<span><b>A person acts.</b> In this run people are simulated: a script decides what they know.</span></li>',
            f'      <li>{icon("model")}<span><b>A language model or agent acts.</b> It words the rep’s replies and, as his assistant, files what he says.</span></li>',
            '      <li><span class="pill-key" aria-hidden="true"></span><span><b>Code acts.</b> The loop’s own code calls no model; the model at listening and asking is part of the simulation.</span></li>',
            '      <li><span class="pill-key mark" aria-hidden="true"></span><span><b>Yellow steps</b> are where what people know enters: listening and asking.</span></li>',
        ]
    )
    watching = (
        f"A simulated juice company. A customer, S01, may add {gap['extra']} cases to the delivery "
        f"on {gap['delivery']}, and the plan has {gap['scheduled'] - gap['firm']} spare, so "
        f"{gap['uncovered']} are not covered. "
        f"By {next(b for b in first if b['step'] == 'decide')['at']} the loop must decide whether to buy a spare batch. "
        f"The person who would know is {rep['name']}, the sales rep. The loop listens to what he already says, "
        f"asks him when a question is worth its cost, and checks his answer against the order book the next day. "
        f"Each example is one recorded branch of the same first Monday, followed by its next bid. {data['scope']}."
    )
    n = run_totals(who)
    gained = sum(e["net"] > 0 for e in data["examples"])
    nets = [(e, e["beats"][-1]["net"]) for e in data["examples"]]
    won = [e for e, v in nets if v > 0]
    lost = [e for e, v in nets if v < 0]
    level = [e for e, v in nets if v == 0]
    each = {v for e, v in nets if v > 0}
    parts = []
    if won:
        parts.append(f"{which(won)} " + (f"each gained {units(each.pop(), sign=False)}" if len(each) == 1 else "gained"))
    if lost:
        parts.append(f"{which(lost)} lost")
    if level:
        parts.append(f"{which(level)} matched records alone")
    second = ", ".join(parts[:-1]) + (" and " if len(parts) > 1 else "") + parts[-1]
    totals = (
        "Nets are in units of one case’s sale price, against records alone: a buyer that reads "
        f"the same messages but never asks. On the first Monday {COUNT[gained].lower()} of the "
        f"{COUNT[len(data['examples'])].lower()} examples gained; on the second bid {second}. "
        f"Across all {n['decisions']} decisions in the primary setting, where replies can be late or missing "
        f"and the rep may withhold a correction, the loop gained on {n['gained']}, lost on "
        f"{n['lost']} and matched records alone on {n['same']}; it made {n['calls']} calls and finished "
        f"{n['net']}. The buyer who always asks made {n['ordinary_calls']} calls and finished "
        f"{n['ordinary_net']}. In a check made after the run, carrying trust in {rep['first']} from the "
        f"first Monday to the second cost {n['reset']} more than resetting it, over all the chosen pairs."
    )
    same = [e for e in data["examples"] if units(e["net"]) == units(-round(float(n["reset"]) * 100))]
    if same:
        totals += f" That total is separate from the {ORDINAL[same[0]['rank']]} example’s loss of the same size."
    title = "TacitCast · Should the buyer ask the sales rep first?"
    description = "A recorded run: TacitCast listens to what a sales rep already says and asks only when a question is worth its cost."
    return head(title, description) + INDEX.substitute(
        brandmark=BRANDMARK,
        tagline=escape(typo(text["tagline"])),
        uncovered=gap["uncovered"],
        delivery=gap["weekday"],
        decision_day=gap["decision_day"],
        extra=gap["extra"],
        deadline=next(b["at"] for b in first if b["step"] == "decide"),
        tally=order_tally(gap),
        buttons=buttons,
        watching=escape(watching),
        count=COUNT[len(data["examples"])],
        rule=escape(data["rule"]),
        items=items,
        totals=escape(totals),
        legend=legend,
        repository=REPOSITORY,
    )


FINDINGS = Template(
    """<body class="read-page">
<header class="bar">
  <a class="brand" href="index.html" aria-label="TacitCast, the recorded run">$brandmark<span><span class="brand-name">TacitCast</span><span class="brand-line">$tagline</span></span></a>
  <nav aria-label="Pages"><a href="index.html">The recorded run</a></nav>
</header>
<main class="read">
<h1>What TacitCast found</h1>
<p class="lede">Published methods can improve forecasts when someone hands them the right context. A sales rep’s message, for example, has to reach the forecast for the right product, shop and week. This research starts from the premise that most businesses have no one whose job is to prepare that context.</p>
<p class="question">$question</p>

<h2>Results</h2>
<p class="labels-note">Each result carries its label. <span class="label">Development</span> means the data also shaped the method, so the result is not a clean test. <span class="label">Locked</span> tasks were set aside before a study wrote its rules, but earlier studies had scored them, so they are not an unseen test either. <span class="label">Chosen cases</span> were built by hand to show the mechanism: the cases, and how often each occurs, are design choices.</p>

<h3>What listening recovered</h3>
<p class="result"><span class="label">Development</span> On $dev_tasks Dr-CiK tasks, an earlier listener, whose code has a language model read the documents, recovered <strong>$dev_share</strong> of the gain that handing over the right evidence gives, with zero questions. Against history alone, $dev_better forecasts improved, $dev_worse got worse and $dev_tied stayed the same. Average error fell by $dev_gain (95% interval $dev_low to $dev_high).</p>
<p class="result"><span class="label">Locked</span> In a later study a simulated assistant read each task’s own documents and filed quoted claims. On $lock_tasks locked tasks it helped $lock_better forecasts and harmed $lock_worse. Estimated recovery was $lock_share (95% interval $lock_low to $lock_high), so <strong>a gain was not confirmed</strong>; with two tasks from one template left out it was $lock_without.</p>
<figure>
  $recovery_picture
  <figcaption>Error with history alone, with listening, and with the right evidence handed over. Lower is better. The shaded share is what listening recovered; the locked share is not confirmed.</figcaption>
</figure>

<h3>Applying context once someone has found it</h3>
<p class="result"><span class="label">Development</span> GIFT-Eval-CTX: applying changes calculated from actual outcomes cut forecast error by <strong>$gift_drop</strong> across $gift_windows windows. That came close to the published rules method ($gift_ours against $gift_rules, or $gift_excess higher error) and trailed MoiraiAgent ($gift_agent). The rules used a different base model. There is no uncertainty interval.</p>
<p class="result"><span class="label">Development</span> Dr-CiK: on $cik_tasks tasks held out for one study, which earlier studies had scored, supplied evidence cut TimesFM’s error from $cik_before to $cik_after (95% interval for the drop, $cik_low to $cik_high). It also beat the best method tested without context by $cik_best.</p>

<figure>
  $supplied_picture
  <figcaption>Each panel uses its own error measure. On Dr-CiK the comparison with the same direct prompt given the evidence was inconclusive.</figcaption>
</figure>

<h3>Strict source checks</h3>
<p class="result"><span class="label">Development</span> Requiring two independent sources left all $src_tasks forecasts unchanged. Accepting a single dated report from an authorised source changed $src_changed forecast and made it worse.</p>

<figure>
  $changes_picture
  <figcaption>Two records received the same filings. The strict record ran under two source rules. Each row groups forecasts by outcome. The authority of a source was simulated.</figcaption>
</figure>

<h3>The purchase demonstration</h3>
<p class="result"><span class="label">Chosen cases</span> On $pairs chosen pairs of Mondays at a fictional juice company, three buyers saw the same routine messages and bookings. When every call brought the correct allocation on time, always asking gained <strong>$oracle_ordinary</strong> over records alone and the loop <strong>$oracle_loop</strong> with $oracle_calls calls. In the primary setting the rep’s information could be stale, replies could be late or missing, and he could withhold a correction. There records alone cost least: always asking finished $primary_ordinary with $primary_ordinary_calls calls, the loop $primary_loop with $primary_loop_calls. The loop made $fewer fewer calls, spent $call_saving less on them and lost $extra_loss more on missed sales and write-offs. In a check made after the run, carrying trust in the rep from the first Monday to the second cost $reset more than resetting it, over all the chosen pairs. One unit is one case’s sale price.</p>
<figure>
  $asking_picture
  <figcaption>Net against records alone, and calls made, in all four settings. <a href="index.html">The recorded run</a> follows one of these orders step by step.</figcaption>
</figure>

<h3>The annual test</h3>
<p class="result"><span class="label">Development</span> Supplying every report free showed no annual saving over $years simulated years. The estimate was $annual (95% interval about $annual_low to $annual_high). No loop ran in this comparison.</p>

<h2>How the loop works</h2>
<p>A forecast can miss because the history is misleading or because something is about to change. TacitCast records each source and any available dates. It can repair the history before running a model again, or adjust just the future dates the claim covers.</p>
<figure>
  $cover_picture
  <figcaption><strong>The TacitCast loop.</strong> Steps 1 to 4 turn a request into a decision. Steps 5 to 10 run round the claim record: the loop scores past forecasts, a language model helps judge which misses need context, and the loop looks up who knows, listens or asks, and applies the claim to the next forecast. Some results go straight back without the review. A robot head marks a language model acting and a plain box is code. The people and assistants were simulated. Separate studies tested different parts, and no study ran the whole loop; the figure below is the close-up.
    <a href="$repository/blob/main/tacitcast/docs/architecture.md#from-the-cover-to-the-detailed-figure">Each step and its components</a>
  </figcaption>
</figure>
<figure>
  $loop_picture
  <figcaption>The panels connect separate studies. The field owner is a simulated person: a script fixed what they knew, and a language model worded their replies.
    <p><strong>(a) Forecasting and diagnosis.</strong> Dr-CiK used TimesFM 2.5 as the base. Chronos-2, Chronos-Bolt Base and TiRex also ran without context. The study <a href="$repository/blob/main/tacitcast/docs/public-data.md#local-models-and-licences">excluded TiRex as a base</a> because its licence adds commercial conditions. The full GIFT-Eval-CTX comparison used released Chronos-2 forecasts and supplied effects calculated from outcomes.</p>
    <p><strong>Asking on Dr-CiK.</strong> Separate experiments let a simulated document holder, series owner or colleague answer a question. They ran apart from listening alone and used different question policies from the buyer in (b).</p>
    <p><strong>(b) Asking and deciding.</strong> The simulated rep’s assistant files claims. The buyer prices the question in code. Only the order book updates trust.</p>
    <p><strong>(c) Planning and replay.</strong> The weekly forecast used supplied reports. Code drafted the plan for a planner to accept or edit. Replay accepts by default. Paired replay recomputed the forecast and plan with and without a fact and its revisions.</p>
    <a href="$repository/blob/main/tacitcast/docs/architecture.md#the-diagram-element-by-element">Each component and its code</a>
  </figcaption>
</figure>

<div class="reading">
<h2>The author’s reading</h2>
<p>$reading</p>
</div>

<p class="limits">People and their assistants were simulated, and there has been no live company trial. <a href="$repository/blob/main/tacitcast/docs/limitations.md">Limitations and next work</a></p>

<footer>
<p>$personal</p>
<p><a href="$repository">The code and the full write-up</a> · <a href="$repository/blob/main/tacitcast/docs/claims.md">Where every number comes from</a> · <a href="index.html">The recorded run</a></p>
</footer>
</main>
<script src="loop.js"></script>
</body>
</html>
"""
)


def figure_size(path):
    svg = path.read_text(encoding="utf-8")
    width, height = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups()
    desc = re.search(r"<desc[^>]*>(.*?)</desc>", svg, re.DOTALL).group(1)
    return round(float(width)), round(float(height)), desc


def picture(name, lazy=True):
    """A figure in light and dark, drawn narrow for phones."""
    w, h, alt = figure_size(ROOT / "docs" / f"{name}.svg")
    nw, nh, _ = figure_size(SITE / "figures" / f"{name}-narrow.svg")
    phone = "(max-width: 839px)"
    return "\n".join(
        [
            "<picture>",
            f'    <source media="{phone} and (prefers-color-scheme: dark)" srcset="figures/{name}-narrow-dark.svg" width="{nw}" height="{nh}">',
            f'    <source media="{phone}" srcset="figures/{name}-narrow.svg" width="{nw}" height="{nh}">',
            f'    <source media="(prefers-color-scheme: dark)" srcset="figures/{name}-dark.svg">',
            f'    <img src="figures/{name}.svg" width="{w}" height="{h}" alt="{alt}"' + (' loading="lazy">' if lazy else ">"),
            "  </picture>",
        ]
    )


def findings_numbers():
    """Every number on the findings page, read from the result files."""
    import plot_comparisons
    import plot_recovery

    dev, lock = plot_recovery.rows()
    share = lambda v: f"{v * 100:.1f}%"
    whole = lambda v: minus(f"{v * 100:+.0f}%")
    windows, base, ours, rules, agent = plot_comparisons.gift()
    held = plot_comparisons.heldout()
    drop = held["changes"]["stack"]
    best = next(c for c in held["decision"]["clear"] if c["control"] == "direct_none" and c["arm"] == "stack")
    strict = json.loads((ROOT / "public/pwd6/results/summary.json").read_text())["coverage"]["strict"]
    if strict["corroborated"]["changes"] != 0:
        raise ValueError("The two-source check changed a forecast")
    summary = json.loads((RESULTS / "summary.json").read_text())
    r = summary["results"]
    calls = lambda arm: arm["costs"]["fee"] + arm["costs"]["attention"]
    losses = lambda arm: arm["costs"]["missed"] + arm["costs"]["expired"]
    primary = r["human-rate"]
    ordinary_calls = primary["ordinary"]["burden"]["sent"]
    loop_calls = primary["pwd6"]["burden"]["sent"]
    annual_row = next(
        line for line in (ROOT / "docs/headroom.md").read_text(encoding="utf-8").splitlines() if line.startswith("| PW2d ·")
    )
    acells = [c.strip() for c in annual_row.strip("|").split("|")]
    comparator = float(acells[2].replace(",", ""))
    annual = re.search(r"\(([-+\d.]+%)\)", acells[3]).group(1)
    low, high = (float(x) for x in re.findall(r"[-+][\d.]+", acells[4]))
    years = re.search(r"over (\d+) development years", (ROOT / "docs/headroom.md").read_text(encoding="utf-8")).group(1)
    return {
        "dev_tasks": dev["tasks"],
        "dev_share": share(dev["recovery"]),
        "dev_better": dev["counts"][0],
        "dev_worse": dev["counts"][1],
        "dev_tied": dev["counts"][2],
        "dev_gain": f"{dev['gain']:.4f}",
        "dev_low": f"{dev['interval'][0]:.4f}",
        "dev_high": f"{dev['interval'][1]:.4f}",
        "lock_tasks": lock["tasks"],
        "lock_better": lock["counts"][0],
        "lock_worse": lock["counts"][1],
        "lock_share": share(lock["recovery"]),
        "lock_low": whole(lock["share_interval"][0]),
        "lock_high": whole(lock["share_interval"][1]),
        "lock_without": share(lock["without_template"] / 100),
        "reset": re.search(
            r"Keeping history cost each C (\d+\.\d+)", (ROOT / "docs/loop-demo.md").read_text(encoding="utf-8")
        ).group(1),
        "gift_drop": f"{(1 - ours / base) * 100:.1f}%",
        "gift_windows": windows,
        "gift_ours": f"{ours:.3f}",
        "gift_rules": f"{rules:.3f}",
        "gift_excess": f"{(ours / rules - 1) * 100:.1f}%",
        "gift_agent": f"{agent:.3f}",
        "cik_tasks": held["n"],
        "cik_before": f"{held['models']['timesfm']['sCRPS']:.3f}",
        "cik_after": f"{held['models']['stack']['sCRPS']:.3f}",
        "cik_low": f"{drop['interval'][0]:.3f}",
        "cik_high": f"{drop['interval'][1]:.3f}",
        "cik_best": f"{best['relative'] * 100:.1f}%",
        "src_tasks": strict["corroborated"]["tasks"],
        "src_changed": {1: "one"}.get(strict["issuer"]["changes"], str(strict["issuer"]["changes"])),
        "pairs": re.search(r"on (\d+) chosen pairs", summary["scope"]).group(1),
        "oracle_ordinary": units(r["oracle"]["ordinary"]["net"], sign=False),
        "oracle_loop": units(r["oracle"]["pwd6"]["net"], sign=False),
        "oracle_calls": r["oracle"]["pwd6"]["burden"]["sent"],
        "primary_ordinary": units(primary["ordinary"]["net"]),
        "primary_ordinary_calls": ordinary_calls,
        "primary_loop": units(primary["pwd6"]["net"]),
        "primary_loop_calls": loop_calls,
        "fewer": f"{round((ordinary_calls - loop_calls) / ordinary_calls * 100)}%",
        "call_saving": units(calls(primary["ordinary"]) - calls(primary["pwd6"]), sign=False),
        "extra_loss": units(losses(primary["pwd6"]) - losses(primary["ordinary"]), sign=False),
        "years": years,
        "annual": minus(annual),
        "annual_low": minus(f"{low / comparator * 100:+.1f}%"),
        "annual_high": minus(f"{high / comparator * 100:+.1f}%"),
    }


def findings_html(text):
    values = {k: escape(str(v)) for k, v in findings_numbers().items()}
    return head("What TacitCast found", typo(text["tagline"]), "findings.html") + FINDINGS.substitute(
        brandmark=BRANDMARK,
        tagline=escape(typo(text["tagline"])),
        question=escape(typo(text["question"])),
        reading=escape(typo(text["reading"])),
        personal=escape(typo(text["personal"])),
        repository=REPOSITORY,
        cover_picture=picture("overview", lazy=False),
        loop_picture=picture("architecture"),
        recovery_picture=picture("recovery"),
        supplied_picture=picture("supplied"),
        changes_picture=picture("changes"),
        asking_picture=picture("asking"),
        **values,
    )


def outputs():
    text = readme()
    data = page_data()
    files = {
        SITE / "data.js": data_js(data).encode(),
        SITE / "tokens.css": css().encode(),
        SITE / "favicon.svg": FAVICON.encode(),
        SITE / "index.html": index_html(data, text).encode(),
        SITE / "findings.html": findings_html(text).encode(),
    }
    for name in FIGURES:
        files[SITE / "figures" / name] = (ROOT / "docs" / name).read_bytes()
    return files


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="compare without writing")
    args = parser.parse_args()
    for path, data in outputs().items():
        name = path.relative_to(ROOT)
        if args.check:
            if not path.exists() or path.read_bytes() != data:
                raise SystemExit(f"{name} differs from the recorded files")
            print(f"{name} matches")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
