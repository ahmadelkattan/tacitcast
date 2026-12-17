"""Conservative local-clock aliases for attributed date and quantity checking."""

import re

_NUMBERS = [
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
    "thirteen",
    "fourteen",
    "fifteen",
    "sixteen",
    "seventeen",
    "eighteen",
    "nineteen",
]
_TENS = ["twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
_SMALL = "|".join(_NUMBERS)
_WORDS = re.compile(
    r"\b(?:(?:"
    + "|".join(_TENS)
    + r")(?:[ -](?:"
    + "|".join(_NUMBERS[1:10])
    + r"))?|"
    + _SMALL
    + r")(?=[ -](?:fold|times|seconds?|minutes?|hours?|days?|weeks?|percent)\b)",
    re.IGNORECASE,
)
_AM = re.compile(r"(?<![:\d])(\d{1,2}):(\d\d)\s*([ap])\.?m\.?\b", re.IGNORECASE)
_DATE = re.compile(r"\b\d{4}-\d\d-\d\d\b")
_TIME = re.compile(r"(?<![\d:])(\d\d:\d\d(?::\d\d)?)(?![\d:]|\.\d|[+-]\d\d:)")


def _number(m):
    if re.search(
        r"\b(hundred|thousand|million|billion)(?: and)?[ -]$",
        m.string[: m.start()],
        re.IGNORECASE,
    ):
        return m[0]
    s = m[0].lower()
    if s in _NUMBERS:
        return str(_NUMBERS.index(s))
    tens, _, ones = s.replace("-", " ").partition(" ")
    return str(10 * (2 + _TENS.index(tens)) + (_NUMBERS.index(ones) if ones else 0))


def _am(m):
    if not 1 <= int(m[1]) <= 12 or int(m[2]) > 59:
        return m[0]
    h = int(m[1]) % 12 + 12 * (m[3].lower() == "p")
    return f"{h:02d}:{m[2]}"


def normalize(text):
    text = _WORDS.sub(_number, text)
    text = _AM.sub(_am, text)
    text = re.sub(r"(?<=\d)\s*(?:\||/)\s*(?=\d\d:\d\d)", " ", text)
    return text


def dated(text):
    """Expand standalone times only under a unique explicit document date."""
    days = set(_DATE.findall(text))
    if len(days) != 1 or re.search(
        r"\b(?:following|next|prior|previous) day|tomorrow|yesterday|overnight",
        text,
        re.IGNORECASE,
    ):
        return text
    day = next(iter(days))

    def qualify(m):
        before = text[max(0, m.start() - 11) : m.start()]
        if before in (day + " ", day + "T"):
            return m[0]
        if re.search(
            r"duration[: ]*$", text[max(0, m.start() - 30) : m.start()], re.IGNORECASE
        ):
            return m[0]
        return day + " " + m[0]

    return _TIME.sub(qualify, text)


def check_clock(w):
    """Resolve unambiguous precision aliases without guessing a day or omitting seconds."""
    from dataclasses import replace

    fields = {}
    times = set(re.findall(r"\b\d{4}-\d\d-\d\d[ T]\d\d:\d\d(?::\d\d)?\b", w.quote))
    for k in ("start", "end"):
        token = getattr(w, k)
        if not token:
            continue
        if token in times:
            continue
        if re.fullmatch(r"\d\d:\d\d(:\d\d)?", token):
            options = [stamp for stamp in times if stamp[11:] == token]
            if len(options) == 1:
                fields[k] = options[0]
        elif len(token) in (16, 19):
            alias = (
                token + ":00"
                if len(token) == 16
                else token[:16]
                if token.endswith(":00")
                else None
            )
            if alias in times:
                fields[k] = alias
    return replace(w, **fields)
