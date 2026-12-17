"""Receipt archive with one serialized writer, in-flight reservations and replay by default."""

import fcntl
import json
from decimal import Decimal
from hashlib import sha256
from threading import Lock

import llm
from public.model import _locks
from public.pwd3.io import parse
from public.pwd5.tape import _body, _ceiling, _complete, _dollars, _request, _write

from .inputs import BUILD, ROOT

STAGES = ("reply", "relay", "direct", "native")


def manifest():
    return "".join(
        f"{sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT)}\n"
        for p in sorted(ROOT.rglob("*"))
        if p.is_file() and p.name != "SHA256SUMS"
    )


class Tape:
    def __init__(self, record=False, limit=8):
        self.lock = Lock()
        self.writer = None
        self.limit = min(_dollars(limit), Decimal(12))
        self.spent = Decimal(0)
        self.rows = {}
        self.used = set()
        self.failed = set()
        if record:
            BUILD.mkdir(parents=True, exist_ok=True)
            self.writer = (BUILD / "tape.lock").open("a")
            fcntl.flock(self.writer, fcntl.LOCK_EX | fcntl.LOCK_NB)
            for path in (BUILD / "pending").glob("*.json"):
                self.spent += Decimal(json.loads(path.read_bytes())["reserved"])
                self.failed.add(path.stem)
        for stage in STAGES:
            path = ROOT / stage / "archive.jsonl"
            if path.exists():
                for raw in path.read_bytes().splitlines():
                    key, receipt = json.loads(raw)
                    if (stage, key) in self.rows:
                        raise ValueError("Duplicate receipt")
                    self.rows[stage, key] = receipt
                    self.spent += _dollars(receipt["cost"])

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        if self.writer:
            self.writer.close()

    def request(self, stage, prompt, data, *, tokens, strong=False, native=None):
        if stage not in STAGES:
            raise ValueError("Unknown channel")
        body, edits = _body(prompt, data, 0, tokens, strong, native)
        payload = llm._encode(body)
        key = sha256(payload).hexdigest()
        with _locks[stage, key]:
            if (stage, key) not in self.rows:
                if not self.writer or self.writer.closed:
                    raise FileNotFoundError(f"Missing receipt {stage}/{key}")
                path = ROOT / stage / "archive.jsonl"
                pending = BUILD / "pending" / f"{key}.json"
                estimate = _ceiling(body, len(payload))
                with self.lock:
                    if key in self.failed or self.spent + estimate > self.limit:
                        raise RuntimeError("Unresolved request or budget limit")
                    request, secret = _request(payload)
                    _write(pending, {"stage": stage, "reserved": str(estimate)}, "xb")
                    self.failed.add(key)
                    self.spent += estimate
                receipt = _complete(request, secret, body, edits)
                with self.lock:
                    _write(path, [key, receipt], "ab")
                    self.rows[stage, key] = receipt
                    self.spent += _dollars(receipt["cost"]) - estimate
                    pending.unlink()
                    self.failed.remove(key)
            row = self.rows[stage, key]
            if row["model"] != body["model"]:
                raise ValueError("Model changed")
            with self.lock:
                self.used.add((stage, key))
            return parse(row["text"]), key
