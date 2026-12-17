"""Write-side schema, conservative intake, and units for the current record."""

import re
from dataclasses import replace

import numpy as np

from .. import amount as frozen_amount
from .. import form as old

Note = old.Note
WHAT = {
    **old.NOTE_WHAT,
    "gradual": "a ramp or taper to the stated final value over the interval, not a step",
    "point": "one observed or predicted value at an instant, without a duration",
    "unchanged": "nothing changes here, including an explicit return to normal or local exception",
    "other": "none of the above or cause only. Do not infer the effect from its cause",
}


def tool():
    fields = {**old.NOTE_FIELDS, "what": WHAT, "topic_words": old.FIELDS["topic_words"]}
    return old.schema(
        old.NAME,
        old.DESCRIPTION + " File uncertain leads too. Use other when the listed effects do not fit. "
        "A nearby closure alone does not mean demand stops. Use unchanged for an unaffected site.",
        fields,
        required=("series", "what", "claim_words", "status"),
    )


def parse(call, origin=""):
    data = old._unwrap(call)
    if not isinstance(data, dict):
        return None
    kind = old._choice(data.get("what"), WHAT)
    if kind and kind not in WHAT:
        kind = "other"
    n = old.parse({**data, "what": "event" if kind and kind not in old.WHAT else kind}, origin)
    if n is None:
        return None
    status = n.status if old._choice(data.get("status"), old.STATUS) else "possible"
    return replace(n, what=kind, status=status)


def read(words):
    """Reduce like-unit ranges before asking the frozen size reader for the unit."""
    return frozen_amount.read(size_text(words))


# Keep the frozen reader's digit grammar, including grouped thousands and decimal commas.
_ENDPOINT = rf"(×?)([+−-]?{frozen_amount._DIGITS})\s*(%|per\s*cent\b|times\b|x\b|units?\b)?"
_RANGE = re.compile(rf"(between\s+)?{_ENDPOINT}\s*(-|–|—|to|and)\s*{_ENDPOINT}(.*)", re.IGNORECASE)
_UNSUPPORTED = re.compile(
    r"\bor\b|\b(?:hundred|thousand|million|billion|trillion)s?\b|(?<=\d)(?:k|m|mn|bn)\b"
    r"|\bby\b.*?\bunits?\b(?!\s*(?:per|every|each|/))"
    r"|\bunits?\s+(?:higher|lower|above|below|more|less|increase|decrease|rise|fall|change)\b",
    re.IGNORECASE,
)


def _unit(prefix, suffix):
    if prefix and suffix:
        return None
    if prefix or suffix in ("x", "times"):
        return "times"
    if suffix and suffix.startswith(("p", "%")):
        return "%"
    return "units" if suffix else ""


def size_text(words):
    """Leave alternatives, unsupported scales and changes in units for a question."""
    if re.search(
        r"\b(?:from|approx(?:imately)?|about)\b.+\bto\b|\d\s*/\s*\d|\b(?:up|down)\s+\d[.,\d]*\s+units?\b",
        words,
        re.IGNORECASE,
    ):
        return ""
    return range_text(words)


def range_text(words):
    if _UNSUPPORTED.search(words):
        return ""
    words = re.sub(r"(?<!\w)[xX]\s*(?=\d)", "×", words)
    match = _RANGE.fullmatch(words.strip().casefold())
    if not match:
        return words
    between, left_x, a, left_suffix, join, right_x, b, right_suffix, tail = match.groups()
    if join == "and" and not between:
        return ""
    left, right = _unit(left_x, left_suffix), _unit(right_x, right_suffix)
    if left is None or right is None or (left and left != right) or re.match(r"[\d:/-]", tail.lstrip()):
        return ""
    low, high = (frozen_amount._value(x.lstrip("+")) for x in (a, b))
    if low is None or high is None:
        return ""
    # The frozen reader expects fixed-point text. Avoid both rounding to six figures and scientific notation.
    midpoint = np.format_float_positional(low / 2 + high / 2, trim="-")
    return f"{midpoint} {right} {tail.lstrip()}".strip()
