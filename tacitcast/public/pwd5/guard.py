"""Restrict a prediction process to its own detached request files."""

import os
import sys
from pathlib import Path

from public.acquisition.guard import install
from public.pwd4.io import EVALUATION_FILES, EVALUATORS, PERSON, _called_from


def guard(*inputs, desks=False):
    install()
    blocked = EVALUATORS | {"public.pwd5.prepare", "public.pwd5.evaluate", "public.data", "public.metrics"}
    if blocked.intersection(sys.modules):
        raise PermissionError("Evaluation already loaded")
    root = Path("build").resolve().as_posix() + "/"
    allowed = {"loop/pool.json", *inputs}

    def audit(event, args):
        if event == "import" and args[0] in blocked:
            raise PermissionError("Evaluation import")
        if event != "open" or not isinstance(args[0], (bytes, str)):
            return
        path = os.path.realpath(os.fsdecode(args[0])).replace("\\", "/")
        if any(s in path for s in (*EVALUATION_FILES, "/pwd5/results/")):
            raise PermissionError("Evaluation unavailable")
        if not path.startswith(root) or args[1] in ("w", "wb", "x", "xb", "a", "ab"):
            return
        name = path[len(root) :]
        if name.startswith(("models/", "pwd5/pending/")) or name in allowed:
            return
        if desks and name in ("pwd5/full/inputs/known.json", "pwd5/slice/inputs/known.json") and _called_from(PERSON):
            return
        raise PermissionError("Unexpected build input")

    sys.addaudithook(audit)
