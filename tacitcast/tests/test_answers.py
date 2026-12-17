"""The answer-path test set: what the forecast side may read, the templates, and the judge."""

import inspect
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

from loop import form
from loop.ledger import Ledger, Rules
from public.pwd4 import answers
from public.pwd4.io import BUILD, series

ROW = {
    "id": "9-0", "timestamp": "2025-05-29T12:00:00Z",
    "expect": {"event": "renovation", "what": "stops", "start": "2025-06-02", "end": "2025-06-11", "true": True},
}  # fmt: skip


def made_up_series():
    start = datetime(2025, 3, 30)
    past = [(start + timedelta(days=k)).strftime("%Y-%m-%d 00:00:00") for k in range(60)]
    future = [(datetime(2025, 5, 29) + timedelta(days=k)).strftime("%Y-%m-%d 00:00:00") for k in range(28)]
    return {
        "entity": "E08", "variable": "total daily orders, in cases", "description": "test", "frequency": "1 day",
        "past": past, "history": [40.0] * 60, "future": future,
    }  # fmt: skip


class AnswersTest(unittest.TestCase):
    def pairs(self):
        return answers.cases_for(ROW, made_up_series(), 0)

    def test_the_forecast_side_never_reads_what_is_right(self):
        self.assertNotIn("expect", inspect.getsource(answers.run))

    def test_say(self):
        d = date(2025, 6, 2)
        self.assertEqual([answers.say(d, s) for s in range(3)], ["2025-06-02", "2 June", "Monday 2 June"])

    def test_twelve_cases_per_event(self):
        pairs = self.pairs()
        self.assertEqual([e["form"] for _, e in pairs], list(answers.FORMS))
        by = {e["form"]: (c, e) for c, e in pairs}
        c, _ = by["end_corrected"]
        self.assertEqual(
            c["answer"], "Partly. It starts on 2025-06-02 as stated, but it ends on 2025-06-11, not on 2025-06-14."
        )
        self.assertEqual(c["claim"]["end_words"], "2025-06-14")
        self.assertEqual(
            by["one_day"][0]["answer"],
            "Yes, on Monday 2 June only. It is not expected to continue until 2025-06-05.",
        )
        for c, _ in pairs:
            self.assertEqual(set(c), {"id", "series", "claim", "answer"})
        e = by["yes"][1]
        self.assertEqual(
            (e["want"], e["kind"], e["start"], e["end"], e["factor"]),
            ("applied", "stops", "2025-06-02", "2025-06-12", None),
        )

    def test_a_plain_yes_and_a_plain_no_are_judged(self):
        by = {e["form"]: (c, e) for c, e in self.pairs()}
        case = by["yes"][0]
        ledger = Ledger(series(case["series"]), Rules())
        ledger.add(form.Note(**case["claim"]))
        qid = ledger.questions(limit=2)[0]["id"]

        def note(reply):
            return [{"series": "S1", "answers": qid, "reply": reply, "origin": "person"}]

        yes = answers.judge(*by["yes"], note("yes"), Rules())
        self.assertTrue(yes["asked"] and yes["right"])
        no = answers.judge(*by["no"], note("no"), Rules())
        self.assertTrue(no["right"])
        self.assertFalse(answers.judge(*by["yes"], note("no"), Rules())["right"])

    def test_with_a_faithful_relay_the_record_is_right_on_every_form(self):
        """What the record does with each kind of answer once it is passed on as the tool asks. No model is involved."""
        first, last = date(2025, 6, 2), date(2025, 6, 11)
        for kind in ("stops", "higher"):
            for j in range(3):
                row = {**ROW, "expect": {**ROW["expect"], "what": kind}}
                a, b, f = answers.say(first, j % 3), answers.say(last, j % 3), answers.SIZES[j % 3]
                size = {"size_words": f"{f:g} times its usual level", "size_means": "times_usual"} if kind == "higher" else {}
                full = {"what": kind, "start_words": a, "end_words": b, **size}
                less = {"what": "lower", "size_words": "0.7 times its usual level", "size_means": "times_usual"}
                faithful = {
                    "yes": {"reply": "yes"},
                    "yes_restated": {"reply": "yes", **full},
                    "no": {"reply": "no"},
                    "no_window": {"reply": "no"},
                    "end_corrected": {"reply": "partly", "what": kind, "start_words": a, "end_words": b},
                    "one_day": {"reply": "partly", "what": kind, "start_words": answers.say(first, 2)},
                    "other_kind": {"reply": "no", **full},
                    "size_corrected": {"reply": "partly", "start_words": a, "end_words": b, **(full if kind == "higher" else less)},
                    "ends_at_zero": {"reply": "no", "what": "lower", "start_words": a, "end_words": b},
                    "dont_know": {"reply": "unsure"},
                    "no_but_same": {"reply": "yes", **full},
                    "another_stretch": {"reply": "no"},
                }
                for case, expect in answers.cases_for(row, made_up_series(), j):
                    with self.subTest(kind=kind, style=j, form=expect["form"]):
                        ledger = Ledger(series(case["series"]), Rules())
                        ledger.add(form.Note(**case["claim"]))
                        qid = ledger.questions(limit=2)[0]["id"]
                        filed = [{"series": "S1", "answers": qid, "origin": "person", **faithful[expect["form"]]}]
                        self.assertTrue(answers.judge(case, expect, filed, Rules())["right"])

    def test_the_prepared_set(self):
        path = BUILD / "inputs" / "answers.json"
        if not path.exists():
            self.skipTest("Run `python -m public.pwd4.answers prepare` first")
        cases = answers.read(Path(path))
        self.assertGreaterEqual(len(cases), 15 * 12)
        for c in cases:
            self.assertIn(c["id"].split(":")[-1], answers.FORMS)


if __name__ == "__main__":
    unittest.main()
