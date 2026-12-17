"""Forecast side. Arrival lists for a stream: a task's own texts in the order of their own dates.

In real use a text reaches the person's assistant when it is written. The benchmark hands over a pile. Where
a text carries its own date in a header line, that date is taken as when it arrives. A text with no such
line is taken as already there, because nothing says otherwise.

Two worlds are written, both from the texts and the series clock alone (no label, role or target):

* `stream`: every one of the task's own texts, undated ones first, dated ones in date order;
* `strict`: the same without the texts whose own date begins inside the forecast window, or after it by
  less than the length of the series' whole window. Those were written with hindsight and could not have
  arrived in time. Two kinds of text are kept because their date cannot say when they arrived: one dated only
  to the day the forecast starts on, when the forecast starts later that day, and one dated further from the
  series than the series is long. The benchmark moved its series in time and left some documents' dates
  where they were (a memo dated 2023 beside readings from 1996), so such a date is not on the series' calendar.

A third list, `known`, is for the person stand-in only: the person's own documents (the evaluator-made list
`true`) without the ones the strict stream drops. The loop never sees it.
"""

import argparse
import re
from datetime import datetime
from pathlib import Path

from loop import when

from .io import BUILD, read, save

HEADER = re.compile(
    r"^\W*(?:date|dated|report date|date of report|date of issue|issue date|issued|published|publication date|"
    r"date published|filed|logged|log date|entry date|timestamp|date and time|date/time)\b[^:\n]{0,24}:\s*(.+)$",
    re.IGNORECASE | re.MULTILINE,
)


def dated(text):
    """The stretch a text's own header date names, as (first instant, first instant after), or None.

    Only a line among the first fifteen that is labelled as the text's date counts, and only a full date. A
    date inside the body says what the text is about, not when it was written.
    """
    head = "\n".join(text.splitlines()[:15])
    for line in HEADER.finditer(head):
        for stated in when.read(line.group(1)):
            if stated.has_date and stated.year is not None:
                try:
                    found = when.bounds(stated, year=stated.year)
                except ValueError:
                    found = None
                if found:
                    return found
    return None


def arrivals(keys, pool, first, start, end):
    """One task's texts as a stream and as a strict stream.

    `first` is the first reading, `start` the first instant of the forecast and `end` the first instant after it.
    """
    stamped = [(dated(pool[k]), n, k) for n, k in enumerate(keys)]
    stream = [k for d, n, k in stamped if d is None] + [k for d, n, k in sorted((x for x in stamped if x[0]), key=lambda x: (x[0][0], x[1]))]
    late = {k for d, _, k in stamped if d is not None and start <= d[0] < end + (end - first)}
    return stream, [k for k in stream if k not in late]


def prepare(root=BUILD):
    """Write the stream, the strict stream and what the person knows in the strict stream, for one task set."""
    root = Path(root)
    tasks = read(root / "inputs" / "tasks.json")
    own = read(root / "inputs" / "own.json")
    true = read(root / "inputs" / "true.json")
    pool = read(BUILD.parent / "loop" / "pool.json")
    stream, strict, known = [], [], []
    for row, keys, mine in zip(tasks, own, true, strict=True):
        past, future = row["series"]["past"], [datetime.fromisoformat(t) for t in row["series"]["future"]]
        a, b = arrivals(keys, pool, datetime.fromisoformat(past[0]), future[0], future[-1] + (future[-1] - future[-2]))
        stream.append(a)
        strict.append(b)
        known.append([k for k in mine if k in set(b)])
    save(root / "inputs" / "stream.json", stream)
    save(root / "inputs" / "strict.json", strict)
    save(root / "inputs" / "known.json", known)
    texts = sum(map(len, own))
    with_date = sum(dated(pool[k]) is not None for keys in own for k in keys)
    out = {
        "tasks": len(tasks), "texts": texts, "with_a_header_date": with_date,
        "dropped": texts - sum(map(len, strict)), "true_dropped": sum(map(len, true)) - sum(map(len, known)),
        "tasks_losing_a_true_text": sum(len(a) != len(b) for a, b in zip(true, known, strict=True)),
        "tasks_losing_every_true_text": sum(bool(a) and not b for a, b in zip(true, known, strict=True)),
    }  # fmt: skip
    print(out)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--root", default=str(BUILD))
    prepare(p.parse_args().root)
