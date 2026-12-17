# Annotations for the gap split

One file per task that has at least one reference change. A reference
change is an operation the supplied reader applied when it was given the
benchmark's distilled evidence.

Claude Haiku proposed the annotations for the development tasks on
13 December 2026. For each task the model saw
the reference change and the task's supporting documents, and proposed
witnesses: a document ID and a verbatim quote for the start, the end or length,
and the size.

The annotator's opinion is never counted. `python -m public.pwd4.gap verify`
counts a field as stated only when code finds the quote in the named document
and finds the reference value in the quote. Dates are also searched by code in
the full supporting texts. The `notes` fields are the annotator's own words and
are not evidence.

The source documents are from Dr-CiK (Tang et al., arXiv 2605.27904). Quotes
are short excerpts kept for verification.

`gap/` holds the 51 unlocked tasks and no locked task. `final/gap/` holds the 27
locked tasks that have a reference change. Those files were written on 14
December 2026, after the one locked scoring, by the same kind of annotator with
the same brief, and are checked by `python -m public.pwd4.gap verify --locked`.
That command, and the one that builds the annotator's packets, refuse to run
until `results/final/locked.json` exists.
