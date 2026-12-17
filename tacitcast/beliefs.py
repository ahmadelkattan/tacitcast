"""Private, dated views used by the simulator and by the simulated respondents."""

from datetime import date

SCOPE = ("start", "end", "customers", "places", "products")


def snapshots(event, claim):
    """Project complete vintages, with no inheritance from the realized outcome."""
    views = []
    for version in [claim, *claim.get("revisions", [])]:
        stated = version["belief"]
        view = {key: event[key] for key in ("id", "stage", "fact_type")}
        view.update({key: stated[key] for key in SCOPE})
        for optional in ("quote", "direction"):
            if optional in stated:
                view[optional] = stated[optional]
        view["known_from"] = version["known_from"]
        if views and view["known_from"] <= views[-1]["known_from"]:
            raise ValueError("Knowledge vintages must be strictly ordered")
        if view["end"] and date.fromisoformat(view["end"]) < date.fromisoformat(
            view["start"]
        ):
            raise ValueError("Reversed belief interval")
        views.append(view)
    return views
