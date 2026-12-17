"""Offline evaluation only. Label the development sources before seeing any questions.

Run from the repository root with .venv/bin/python -B public/pwd6/opportunity.py.
The only relevance judgment is the supplied supporting-ID list for the *same* task.
A field is evidence that a detail may be available, never the answer itself.
"""

import json
import re
from collections import Counter
from hashlib import sha256
from pathlib import Path

TASKS = Path("build/pwd5/inputs/tasks.json")
POOL = Path("build/loop/pool.json")
LISTS = {
    "oracle": Path("build/pwd5/full/inputs/known.json"),
    "listener": Path("build/pwd5/inputs/strict.json"),
    "colleague": Path("build/pwd6/colleague.json"),
}
OUTPUT = Path("public/pwd6/opportunities.json")

# Match a measurement or close operational proxy and a concrete event vocabulary for each series.
# Terms may be stems. A generic mention of the entity, variable, or report type is insufficient.
VOCAB = {
    "speed": (r"speed|velocity|knots?|momentum", r"propulsion|thrust|hydrodynamic drag|hull resistance"),
    "CPU usage": (
        r"cpu|processor|processing (?:unit|load|activity)|utili[sz]ation|resource (?:use|usage|consumption)",
        r"firmware|patch|deployment|(?:software|hardware|code|system) (?:change|update|bug|failure|integration)|logic (?:error|flaw|failure)",
    ),
    "electricity consumption": (
        r"load|demand|consumption|wattage|energy draw|power draw",
        r"heating|heat wave|heatwave|thermal|cooling|temperature|hvac|shutdown|high.intensity|production surge|overtime|project milestone",
    ),
    "electricity usage": (
        r"load|demand|usage|consumption|wattage|energy draw|power draw",
        r"construction|refurbish|renovat|vacan|unoccupied|reoccup|occupancy|habitab|appliance",
    ),
    "irradiance": (
        r"irradiance|d[nh]i|ghi|radiation|flux|solar power|solar energy",
        r"cloud|overcast|clear sky|sky (?:is|was|remains) clear|sunset|sunrise|solar (?:angle|zenith|elevation)|scattering|condensation",
    ),
    "number of cash withdrawals": (
        r"withdrawal|transaction|dispens|cash demand",
        (
            r"maintenance|downtime|uptime|lockout|lockdown|shutdown|closure|offline|access restriction|powered down|"
            r"replenish|deplet|empty vault|out of cash|stockout|festival|local event|public gathering"
        ),
    ),
    "occupancy rate": (
        r"occupancy|readings|telemetry|sensor output",
        r"maintenance|diagnostic routine|disconnection|hardware failure|offline|outage|shutdown|diversion|lane closure",
    ),
    "road occupancy rates": (
        r"occupancy|traffic|vehicle (?:count|volume|flow)|commuter volume",
        r"holiday|independence day|memorial day|work stoppage|commuting|non.working day",
    ),
    "sales": (
        r"sales|revenue|transaction|units sold|unit movement|spending|demand",
        r"promo|discount|price (?:cut|reduction)|expansion|store opening|launch|inventory|ledger|database",
    ),
    "temperature reading": (
        r"temperature|readings|thermal (?:level|output)|sensor output",
        r"replacement|installation|hardware (?:failure|integration|malfunction)|maintenance|overheat|recalibrat",
    ),
    "traffic": (
        r"traffic|visitors?|attendance|vehicle (?:count|volume|flow)|density|session count",
        r"collision|accident|lane closure|road closure|diversion|rerout|maintenance|events?\b|live session|campaign|broadcast|digital gathering",
    ),
}

CLOCK = r"\b(?:[01]?\d|2[0-3]):[0-5]\d(?::[0-5]\d)?\b"
MONTH = (
    r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|"
    r"sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?"
)
DAY = r"(?:0?[1-9]|[12]\d|3[01])(?:st|nd|rd|th)?"
DATE = rf"\b(?:\d{{4}}-\d\d-\d\d|(?:{MONTH}) {DAY}|{DAY} (?:of )?(?:{MONTH})|\d{{1,2}}(?:st|nd|rd|th))\b"
COUNT = r"(?:\d+(?:\.\d+)?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|(?:twenty|thirty|forty|fifty|sixty)(?:[- ]\w+)?)"
SPAN = rf"\b{COUNT}[- ](?:full )?(?:seconds?|minutes?|hours?|days?|weeks?|months?|years?)\b"
RANGE = rf"(?:{DATE}(?: {CLOCK})?|{CLOCK})\s*(?:to|through|until|[-–—])\s*(?:{DATE}|{CLOCK})"

DIRECTION = (
    r"increas|decreas|declin|diminish|reduc|elevat|higher|lower|heightened|rise|rose|fall|fell|"
    r"surge|spike|peak|drop|plummet|growth|taper|flatline|steady|stable|unchanged|constant|cessation"
)
AMOUNT = (
    r"\d+(?:\.\d+)?\s*(?:%|percent|w\b|kw\b|watts?\b|units\b|knots\b|degrees\b|times\b|[- ]fold\b|x\b|:1\b)|"
    r"\b(?:tripl|quadrupl|doubl|one[- ]tenth)|(?<!non-)\bzero(?![- ](?:hour|degree|point|downtime))\b"
)
QUALITY = (
    r"corrupt|unreliable|invalid (?:data|reading|value)|jitter|overcount|undercount|calculation error|"
    r"(?:digital|electrical|electronic|frequency|signal|sensor|telemetry|data|random|recording) (?:noise|interference)|"
    r"(?:telemetry|signal|sensor) anomal|"
    r"(?:signal|data|telemetry|recording|sensor|measurement|logging) (?:loss|error|fail|degrad|instability|disrupt|malfunction|glitch)|"
    r"(?:missing|erroneous|inflated|inaccurate|distorted|untrusted) (?:data|value|reading|record|metric)"
)
RECOVERY = (
    r"(?:revert|resum|return|restor|recover|stabili[sz])\w*[^.!?]{0,55}\b(?:normal|baseline|standard|reliab|nominal|service|typical|usual)|"
    r"(?:normal|baseline|standard|reliab|nominal|service|typical|usual)\w*[^.!?]{0,55}\b(?:resum|restor|recover)|"
    r"normalization|normalisation|reopen|back to (?:the )?baseline|(?:permanent|persistent) (?:change|shift|reduction|increase)"
)


def nearby(a, b, text):
    """Require the cues to be near each other in one sentence, in either order."""
    return re.search(rf"\b(?:{a})\w*[^.!?]{{0,80}}?\b(?:{b})|\b(?:{b})[^.!?]{{0,80}}?\b(?:{a})", text)


def fields(variable, raw):
    name = "irradiance" if variable.endswith("Irradiance") else variable.removesuffix(" volume")
    target, driver = VOCAB[name]
    text = re.sub(r"[*#_]", " ", raw.lower())
    text = re.sub(r"(?m)^[ \t]*(?:(?:publication|issue|report|entry) )?date *:.*$", "", text)
    text = re.sub(r"\b(?:does not include|does not cover|excludes|does not address)\b[^.\n]*", "", text)
    text = " ".join(text.split())
    evidence = {
        "timing": re.search(rf"{CLOCK}|{DATE}", text),
        "duration": re.search(rf"{SPAN}|{RANGE}", text),
        "driver": re.search(rf"\b(?:{driver})", text),
        "data_quality": re.search(QUALITY, text)
        or nearby(r"data|signal|telemetry|reading|sensor", r"noise|glitch", text),
        "direction": nearby(target, DIRECTION, text) or (name == "speed" and "decelerat" in text),
        "magnitude": nearby(target, AMOUNT, text),
        "recovery": re.search(RECOVERY, text),
    }
    return sorted(k for k, v in evidence.items() if v)


def opportunity(support, available):
    sources = {k: support[k] for k in sorted(support.keys() & set(available)) if support[k]}
    union = sorted({f for fs in sources.values() for f in fs})
    # Timing fragments can supplement other evidence. A bare date or span is insufficient alone.
    return {"eligible": bool(set(union) - {"timing", "duration"}), "fields": union, "sources": sources}


def build():
    tasks = json.loads(TASKS.read_bytes())
    pool = json.loads(POOL.read_bytes())
    lists = {name: json.loads(path.read_bytes()) for name, path in LISTS.items()}
    if len(tasks) != 133 or any(len(rows) != len(tasks) for rows in lists.values()):
        raise ValueError("Expected 133 aligned development rows")
    result = []
    for i, task in enumerate(tasks):
        for rows in lists.values():
            if not isinstance(rows[i], list) or set(rows[i]) - pool.keys():
                raise ValueError(f"Invalid source list at row {i}")
        support = {k: fields(task["variable"], pool[k]) for k in lists["oracle"][i]}
        result.append({name: opportunity(support, rows[i]) for name, rows in lists.items()})
    return result


if __name__ == "__main__":
    labels = build()
    payload = (json.dumps(labels, indent=2, sort_keys=True) + "\n").encode()
    OUTPUT.write_bytes(payload)
    print(sha256(payload).hexdigest(), OUTPUT)
    for name in LISTS:
        rows = [r[name] for r in labels]
        print(
            name,
            sum(r["eligible"] for r in rows),
            sum(len(r["sources"]) for r in rows),
            Counter(f for r in rows for f in r["fields"]),
        )
