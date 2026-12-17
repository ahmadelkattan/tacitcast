"""Publish only the human record from the chosen Monday, through lock."""

import json

from company.pw4.record import FOLDER

from .export import HERE, LABEL, dumps

EXAMPLES = {"confirmation": "on-time", "replacement": "corrected"}


def snapshot(trace):
    events = [json.loads(line) for line in trace.splitlines()]
    cut = next(e["at"] for e in events if e["step"] == "release")
    visible = [e for e in events if e["at"] <= cut]
    index = {e["id"]: e for e in visible}
    entries = []
    for e in visible:
        if e["step"] != "version":
            continue
        msg = index[e["message"]]
        filing = index[e["message"] + "/filing"]
        entries.append(
            {
                "source": msg["source"],
                "text": msg["text"],
                "issued": msg["issued"],
                "reading": filing["reading"],
                "record": e["record"],
            }
        )
    retired = {e["record"]["replaces"] for e in entries}
    for entry in entries:
        entry["superseded"] = entry["record"]["id"] in retired
    return dumps(
        {"scope": LABEL, "event": events[0]["event"], "as_of": cut, "entries": entries},
        True,
    )


if __name__ == "__main__":
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name, branch in EXAMPLES.items():
        data = snapshot((HERE / "trace" / (branch + ".jsonl")).read_text())
        (FOLDER / (name + ".json")).write_text(data, encoding="utf-8")
