"""Count successful, separately saved provider usage receipts once, even across policy runs."""

import json
from collections import defaultdict

from public.model import STACK_ROOT, costs

from .clients import ROOT
from .joint import ARCHIVED, BUILD, check_files


def ledger():
    stages = {}
    seen = set()
    models = defaultdict(float)
    for root in (ROOT, ARCHIVED):
        check_files(root)
        stages[root.name] = costs(root)
        for file in sorted(root.glob("*/archive.jsonl")):
            with file.open() as stream:
                for line in stream:
                    key, r = json.loads(line)
                    if key in seen:
                        raise ValueError(f"Duplicated paid request {key}")
                    seen.add(key)
                    models[r["model"]] += r["cost"]
    return {
        "new_receipts": len(seen),
        "new_usd": sum(models.values()),
        "model_usd": dict(models),
        "stages": stages,
        "previous_stack_usd": sum(x["cost"] for x in costs(STACK_ROOT).values()),
    }


if __name__ == "__main__":
    report = ledger()
    (BUILD / "costs.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report["new_receipts"], round(report["new_usd"], 6))
