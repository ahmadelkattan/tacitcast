"""PW4's three model channels. Only an explicit writer can fill a miss."""

import json
import os
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from threading import Lock

import llm
from public.model import READER_MODEL
from public.pwd3.io import parse
from public.pwd5.tape import (
    _body,
    _ceiling,
    _complete,
    _dollars,
    _request,
    _scrub,
    _write,
)

ROOT = Path(__file__).resolve().parents[1] / "recordings" / "pw4"
BUILD = Path(__file__).resolve().parents[2] / "build" / "pw4"
STAGES = ("file", "word", "read")
LIMIT = Decimal(6)
TOKENS = 180


def _archive(stage):
    path = ROOT / stage / "archive.jsonl"
    if ROOT.is_symlink() or path.resolve() != ROOT.resolve() / stage / "archive.jsonl":
        raise ValueError("Unexpected PW4 archive path")
    return path


def manifest():
    """SHA256SUMS text for the PW4 archives alone."""
    return "".join(
        f"{sha256(path.read_bytes()).hexdigest()}  {stage}/archive.jsonl\n"
        for stage in sorted(STAGES)
        if (path := _archive(stage)).is_file()
    )


def _key(stage, payload):
    return sha256(stage.encode() + b"\0" + payload).hexdigest()


def _check(stage, key, row):
    body = row["request"]
    fields = {k: v for k, v in row.items() if k != "sha256"}
    if (
        row["stage"] != stage
        or key != _key(stage, llm._encode(body))
        or row["sha256"] != sha256(llm._encode(fields)).hexdigest()
        or row["model"] != READER_MODEL
        or body["model"] != READER_MODEL
        or body["max_tokens"] != TOKENS
        or not isinstance(row["text"], str)
        or not row["text"].strip()
        or _scrub(row)[1]
    ):
        raise ValueError("Invalid PW4 receipt")
    for name in ("prompt_tokens", "completion_tokens", "edits"):
        if type(row[name]) is not int or row[name] < 0:
            raise ValueError("Invalid PW4 usage")
    return _dollars(row["cost"])


class Tape:
    """Charges every archive once, including calls unused in the current run.

    A writer also charges unresolved reservations across restarts. Replay uses
    tracked files only. A receipt with unusable JSON replays as an empty dict.
    """

    def __init__(self, record=False):
        if type(record) is not bool:
            raise TypeError("PW4 record must be an explicit boolean")
        self.lock = Lock()
        self.writer = None
        self.pid = os.getpid()
        self.rows = {}
        self.used = set()
        self.failed = set()
        self.valid = {stage: {} for stage in STAGES}
        self.spent = Decimal(0)
        try:
            if record:
                import fcntl

                BUILD.mkdir(parents=True, exist_ok=True)
                self.writer = (BUILD / "tape.lock").open("a")
                fcntl.flock(self.writer, fcntl.LOCK_EX | fcntl.LOCK_NB)
                for path in (BUILD / "pending").glob("*.json"):
                    amount = Decimal(json.loads(path.read_bytes())["reserved"])
                    if not amount.is_finite() or amount <= 0:
                        raise ValueError("Invalid PW4 reservation")
                    self.spent += amount
                    self.failed.add(path.stem)
            pin = ROOT / "SHA256SUMS"
            if (
                ROOT.is_symlink()
                or pin.is_symlink()
                or (pin.exists() and pin.read_text() != manifest())
            ):
                raise ValueError("PW4 archive checksum mismatch")
            for stage in STAGES:
                path = _archive(stage)
                if path.exists():
                    for line in path.read_bytes().splitlines():
                        key, row = json.loads(line)
                        if key in self.rows:
                            raise ValueError("Duplicate PW4 receipt")
                        cost = _check(stage, key, row)
                        body = row["request"]
                        if record and cost > _ceiling(body, len(llm._encode(body))):
                            raise RuntimeError(
                                "Prior PW4 charge exceeded the reserved ceiling"
                            )
                        self.spent += cost
                        self.rows[key] = row
                        if record:
                            self._validate(stage, key, parse(row["text"]))
        except BaseException:
            self.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self):
        with self.lock:
            if self.writer:
                self.writer.close()

    def request(self, stage, prompt, data):
        if stage not in STAGES:
            raise ValueError("Unknown PW4 channel")
        # Canonicalize mapping order even inside the stringified user message.
        body, edits = _body(
            prompt, json.loads(llm._encode(data)), 0, TOKENS, True, None
        )
        payload = llm._encode(body)
        key = _key(stage, payload)
        with self.lock:
            if key not in self.rows:
                if not self.writer or self.writer.closed or self.pid != os.getpid():
                    raise FileNotFoundError(f"Missing PW4 recording {stage}/{key}")
                self._record(stage, key, body, payload, edits)
            row = self.rows[key]
            if row["request"] != body:
                raise ValueError("PW4 request mismatch")
            self.used.add(key)
            parsed = parse(row["text"])
            if self.writer:
                self._validate(stage, key, parsed)
            return parsed, key

    def _validate(self, stage, key, parsed):
        outcomes = self.valid[stage]
        word = parsed.get("text")
        outcomes[key] = (
            isinstance(word, str) and bool(word.strip())
            if stage == "word"
            else parsed.get("kind") in ("lead", "yes", "no", "unknown")
        )
        if len(outcomes) >= 8 and 4 * sum(not ok for ok in outcomes.values()) > len(
            outcomes
        ):
            self.writer.close()
            raise RuntimeError(f"Too many malformed {stage} responses")

    def _record(self, stage, key, body, payload, edits):
        path = _archive(stage)
        pending = BUILD / "pending" / f"{key}.json"
        estimate = _ceiling(body, len(payload))
        if key in self.failed or self.spent + estimate > LIMIT:
            raise RuntimeError("Unresolved PW4 request or budget limit")
        request, secret = _request(payload)
        # No attempt before a durable reservation. Never archive headers.
        _write(pending, {"stage": stage, "reserved": str(estimate)}, "xb")
        self.failed.add(key)
        self.spent += estimate
        receipt = _complete(request, secret, body, edits)
        row = dict(receipt, stage=stage, request=body)
        row["sha256"] = sha256(llm._encode(row)).hexdigest()
        cost = _check(stage, key, row)
        _write(path, [key, row], "ab")
        self.rows[key] = row
        pending.unlink()
        self.failed.remove(key)
        self.spent += cost - estimate
        if cost > estimate:
            self.writer.close()
            raise RuntimeError("PW4 charge exceeded the reserved ceiling")
