# PWD6 errata for the archived experiments

These corrections apply to the historical releases at `bbf31de2`. They supersede the following statements. [PWD4 verifies](../pwd4/final.py) the bytes of both files and every top-level loop module. Editing their docstrings in place would break the archived proof.

* In [Desk](../pwd4/person.py#L28) and [run](../pwd4/listen.py#L48), read the description of the strict respondent as follows. Its file contains the supporting documents that survived [the bounded header filter](../pwd4/stream.py). A missing or ambiguous header, a sufficiently remote future date and a day-only header on a day that has already started can pass. Neither publication nor receipt by issue time was established. In the PWD5 **development** control, 1,256 of 1,474 desk exposures lacked a recognized header.
* [Dr-CiK v2, section 4 and Table 4](https://arxiv.org/html/2605.27904v2) describes a shared search pool of 10,342 documents. The appendix's task-level access description does not imply isolated indexes. The historical comparison in [loop-core](../../docs/loop-core.md) has been corrected.
* All 199 labelled Dr-CiK tasks are development data. “Locked” describes an earlier procedure. The [split](../pwd4/locked.json) shows that 32 of those 66 tasks, in 12 blocks, also belonged to the PWD2 comparator's design split. Compare with [the earlier comparator](../baselines/study.py). Prior exposure limits inference. Neither its direction nor its size follows from overlap alone.

The original recordings, results, configuration and source hashes remain in place. No updated score on the spent tasks is reported here.
