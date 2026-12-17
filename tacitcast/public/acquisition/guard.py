"""Defence in depth for the detached prediction command, not a hostile-code sandbox."""

import os
import sys


def forbidden(path, *, privileged=False):
    if not isinstance(path, (str, bytes, os.PathLike)):
        return False
    s = "/" + os.fsdecode(path).replace("\\", "/").lstrip("/")
    if not privileged and s.endswith("-gold.json"):
        return True
    return any(
        token in s
        for token in (
            "/build/loop/fit.json",
            "/build/loop/fit/",
            "/build/stack/",
            "/build/public/",
            "/build/official/",
            "/public/split-v2.json",
            "/Dr-CiK_public.tar.gz",
            "/description.jsonl",
            "/description-grid.jsonl",
            "/public/release/",
            "/public/acquisition/release/",
            "/truth/",
        )
    )


def install(*, privileged=False):
    def audit(event, args):
        if (
            event == "open"
            and args[1] not in ("w", "wb", "x", "xb")
            and forbidden(args[0], privileged=privileged)
        ):
            raise PermissionError("Evaluation files cannot enter a forecast")
        if event == "import" and args[0] in (
            "public.data",
            "public.audit",
            "public.metrics",
            "public.evaluate",
            "public.acquisition.fit",
            "public.baselines.study",
        ):
            raise PermissionError("Evaluation import in prediction")

    sys.addaudithook(audit)
