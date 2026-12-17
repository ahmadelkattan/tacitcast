"""Evaluator-only construction of simulated custodians from development documents."""

from collections import defaultdict
from hashlib import sha256

from public.acquisition.analysis import roles_for
from public.acquisition.people import role

from .io import BUILD, save
from .prepare import development


def partition(sources, support):
    """Split each inferred job by provenance. Membership alone names a person.

    Reversing all binary tags leaves the detached directory byte-identical.
    Two holders of the same job reveal that there are two slices. The roster
    does not identify which one contains evidence or expose document counts.
    """
    groups = defaultdict(list)
    for s in sources:
        groups[role(s.text), support[s.id]].append(s.id)
    mapping, labels = {}, {}
    for (job, flag), members in groups.items():
        keys = sorted(members)
        person = sha256(("pwd3/person/" + "/".join(keys)).encode()).hexdigest()[:20]
        if person in mapping or len(set(keys)) != len(keys):
            raise ValueError("Duplicate custodian or document")
        mapping[person] = {"job": job, "keys": keys}
        labels[person] = flag
    return dict(sorted(mapping.items())), dict(sorted(labels.items()))


def build():
    rows, _ = development()
    roles = roles_for(rows)
    people, labels = [], []
    for r in rows:
        flags = {s.id: roles[r.task.id, s.id] == "supporting" for s in r.messages}
        mapping, expected = partition(r.messages, flags)
        people.append(mapping)
        labels.append(expected)
    save(BUILD / "people.json", people)
    save(BUILD / "labels" / "people.json", labels)


if __name__ == "__main__":
    build()
