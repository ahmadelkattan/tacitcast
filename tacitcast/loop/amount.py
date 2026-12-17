"""Read stated sizes from words: the number and what it measures. Standard library only."""

import math
import re
from dataclasses import dataclass

from . import when

_WORD = when.WORDNUM
_DIGITS = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+|,\d{1,2}(?!\d))?"  # "1,500", "2.5", and the decimal comma of "2,5"
_NUMBER = re.compile(
    rf"(?<![\w.,:/])(?<![A-Za-z]-)(?<![A-Za-z]\d-)(?<![A-Za-z]\d\d-)"
    rf"(?:(?P<digits>[-−]?{_DIGITS})(?!\w|,\d|\.\d|:\d)|\b(?P<word>{_WORD})\b)",
    re.IGNORECASE,
)
_PERCENT = re.compile(r"\s*(?:%|per\s*cent\b|percent\b)", re.IGNORECASE)
_POINTS = re.compile(r"\s*(?:percentage[\s-]+points?\b|pp\b)", re.IGNORECASE)
_FOLD = re.compile(
    rf"(?<![\w.,])(?:(?P<n>\d+(?:[.,]\d+)?)\s*(?:times\b|x(?![\w])|-?fold\b)|(?P<w>{_WORD})[\s-]?(?:times\b|fold\b)|[×](?P<m>\d+(?:[.,]\d+)?))",
    re.IGNORECASE,
)
_UNITS = r"(?:seconds?|minutes?|mins?|hours?|hrs?|days?|weeks?|months?|years?)"
_FACTOR = re.compile(
    rf"\b(?P<w>doubl(?:e|ed|es|ing)|twice|tripl(?:e|ed|es|ing)|treble[ds]?|quadrupl(?:e|ed|es|ing)|quintupl(?:e|ed|es|ing)|half|halved|halves)\b"
    rf"(?![-\w])(?!\s+(?:an?\s+)?{_UNITS}\b)(?!\s+(?:a|an|per|each|every)\s+{_UNITS}\b)(?!\s+(?:daily|weekly|hourly)\b)",
    re.IGNORECASE,
)
_FACTORS = {"doubl": 2.0, "twice": 2.0, "tripl": 3.0, "trebl": 3.0, "quadrupl": 4.0, "quintupl": 5.0, "half": 0.5, "halve": 0.5}
_PARTS = {
    "half": 2, "halve": 2, "third": 3, "quarter": 4, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8,
    "ninth": 9, "tenth": 10, "twentieth": 20, "hundredth": 100,
}  # fmt: skip
_FRACTION = re.compile(
    rf"(?<![\w.])(?:(?P<n>an?|{_WORD}|\d+)[\s-]+(?P<d>{'|'.join(_PARTS)})s?\b(?![-\w])|(?P<a>\d+)\s*/\s*(?P<b>\d+)(?![\d/])(?=\s+of\b))",
    re.IGNORECASE,
)
_A_AFTER_PART = re.compile(r"\s+(?:of|lower|higher|less|more|below|above|reduction|increase|drop|rise)\b", re.IGNORECASE)
_HALF_BEFORE = re.compile(r"\b(?:first|second|last|other|latter|a|one|the)\s+$", re.IGNORECASE)
_ONE = re.compile(r"\s+(?:of|another|or|that|which|can|could)\b", re.IGNORECASE)
_ONE_BEFORE = re.compile(r"\b(?:no|any|every|each|the|this|that|which)\s+$", re.IGNORECASE)

_UP = r"(?:increas(?:e|ed|es|ing)|ris(?:e|es|en|ing)|rose|grew|grow(?:s|ing|n)?|growth|jump(?:ed|s|ing)?|surg(?:e|ed|es|ing)|climb(?:ed|s|ing)?|gain(?:ed|s)?|up)"
_DOWN = r"(?:decreas(?:e|ed|es|ing)|drop(?:ped|s|ping)?|fall(?:s|ing|en)?|fell|declin(?:e|ed|es|ing)|reduc(?:e|ed|es|ing)|cut|cuts|down|dip(?:ped|s)?|shr(?:ank|unk))"
_LEAD = r"(?:\s+of|(?:\s+[\w-]+){0,4}\s+by)?(?:\s+(?:about|approximately|roughly|nearly|almost|over|exactly|more\s+than))?\s*$"
_UP_BEFORE = re.compile(rf"\b{_UP}{_LEAD}", re.IGNORECASE)
_DOWN_BEFORE = re.compile(rf"\b{_DOWN}{_LEAD}", re.IGNORECASE)
_UP_AFTER = re.compile(r"\s*(?:increase|rise|jump|surge|growth|higher|more|above|greater)\b", re.IGNORECASE)
_DOWN_AFTER = re.compile(r"\s*(?:decrease|drop|fall|decline|reduction|lower|less|below|fewer)\b", re.IGNORECASE)
_OF_AFTER = re.compile(r"\s*of\b", re.IGNORECASE)
_OF_BEFORE = re.compile(r"(?<!\bup\s)\b(?:to|at)\s+(?:(?:only|just|about|approximately|roughly)\s+)?$", re.IGNORECASE)


@dataclass(frozen=True)
class Amount:
    value: float
    means: str
    text: str
    at: int


def _value(text):
    """The number as written, or None. "2,5" is two and a half; "2,500" is two thousand five hundred."""
    text = text.replace("−", "-")
    if re.fullmatch(r"-?\d+,\d{1,2}", text):
        text = text.replace(",", ".")
    value = when.number_value(text)
    return value if value is not None and math.isfinite(value) else None


def _percent_means(before, after):
    if _UP_BEFORE.search(before) or _UP_AFTER.match(after):
        return "percent_up"
    if _DOWN_BEFORE.search(before) or _DOWN_AFTER.match(after):
        return "percent_down"
    if _OF_AFTER.match(after) or _OF_BEFORE.search(before):
        return "percent_of"
    return "percent"


def _numerals(words):
    """Every spelled or digit numeral with its span, leaving out dates and clocks."""
    skip = [(s.at, s.at + len(s.text)) for s in when.read(words)]
    for m in _NUMBER.finditer(words):
        if any(m.start() < e and s < m.end() for s, e in skip):
            continue
        if m["word"] and m["word"].lower() == "one" and (
            _ONE.match(words, m.end()) or _ONE_BEFORE.search(words[:m.start()])
        ):
            continue
        value = _value(m["digits"] or m["word"])
        if value is not None:
            yield m, value


def numbers(words: str) -> list[float]:
    """Every numeral, digits or spelled out, except dates, clocks, ordinals and codes."""
    return [value for _, value in _numerals(words)]


def _fractions(words):
    """"One-tenth of usual", "two thirds lower", "1/4 of capacity": a share, or a rise or fall by that share."""
    for m in _FRACTION.finditer(words):
        if m["a"]:
            top, bottom = float(m["a"]), float(m["b"])
        else:
            one = m["n"].lower() in ("a", "an")
            if one and not _A_AFTER_PART.match(words, m.end()):
                continue  # "a third outage" counts outages
            top, bottom = 1.0 if one else _value(m["n"]), _PARTS[m["d"].lower()]
        if not top or not bottom or not 0 < top / bottom < 1:
            continue
        means = _percent_means(words[:m.start()], words[m.end():])
        if means in ("percent_up", "percent_down"):
            yield m.start(), m.end(), 100 * top / bottom, means
        else:
            yield m.start(), m.end(), top / bottom, "times"


def read(words: str, *, fractions: bool = True) -> list[Amount]:
    """Sizes from left to right: a multiple, a share, a percent of something, a rise, a fall, points or a plain number.

    `fractions` reads spelled shares such as "one-tenth". False is the reading of rounds 1 to 3.
    """
    spans = [(s.at, s.at + len(s.text)) for s in when.read(words)] + when.length_spans(words)
    found = list(_fractions(words)) if fractions else []
    for m in _FOLD.finditer(words):
        value = _value(m["n"] or m["w"] or m["m"])
        if value is not None:
            found.append((m.start(), m.end(), value, "times"))
    for m in _FACTOR.finditer(words):
        before = words[:m.start()]
        word = m["w"].lower()
        if word.startswith("half") and _HALF_BEFORE.search(before):
            continue
        found.append((m.start(), m.end(), next(v for k, v in _FACTORS.items() if word.startswith(k)), "times"))
    for m, value in _numerals(words):
        end = m.end()
        pct = _PERCENT.match(words, end)
        if pct:
            end = pct.end()
            means = _percent_means(words[:m.start()], words[end:])
        elif _POINTS.match(words, end):
            means = "points"  # "5 percentage points higher": a step in the series' own units, not a percent of it
        else:
            means = "plain"
        found.append((m.start(), end, value, means))
    found.sort(key=lambda f: (f[0], f[0] - f[1]))
    out, last = [], -1
    for start, end, value, means in found:
        if start < last or any(start < e and s < end for s, e in spans):
            continue
        out.append(Amount(float(value), means, words[start:end], start))
        last = end
    return out
