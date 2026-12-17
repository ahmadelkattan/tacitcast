"""Tour measurements use turn counts, independent of the wording provider."""

import unittest

from evaluator.tour import incidents, language, naturalness


class WritingTest(unittest.TestCase):
    def test_sent_turns_include_short_replies_and_fold_punctuation(self):
        sample = [
            "Hi! I’ll check the sheet. I'll check the sheet.",
            "Hi, I'll check the sheet, cheers.",
            "Good morning – thank you!",
            "Thanks. Ta.",
            "OK",
            "👍",
        ]
        result = naturalness({"text": s} for s in sample)
        self.assertEqual(result["turns"], 6)
        self.assertEqual(result["openings"], 4)
        self.assertEqual(result["greetings"], 3)
        self.assertEqual(result["thanks"], 3)
        self.assertEqual(result["median"], 3)
        self.assertEqual(result["p90"], 9)
        self.assertEqual(result["repeated_turns"], 2)
        self.assertEqual(
            result["top_phrases"],
            [("hi i'll check the", 2), ("i'll check the sheet", 2)],
        )

    def test_phrase_counts_use_distinct_turns_and_separate_assistant(self):
        line = "ready at the gate"
        rows = [
            {"speaker": "buyer", "text": f"{line} {line}"},
            {"speaker": "assistant", "text": line},
        ]
        self.assertEqual(naturalness(rows[:1])["repeated_turns"], 0)
        names = {"buyer": "Oren", "assistant": "AI", "warehouse": "Leni"}
        self.assertFalse(any(line in part for part in language(rows, names)))
        rows.append({"speaker": "warehouse", "text": line})
        report = "\n".join(language(rows, names))
        self.assertIn(f"“{line}” (2)", report)
        self.assertIn("| Leni | 1 | 0.0% | 0.0% | 4 | 4 | 1 | 0.0% |", report)

    def test_full_quotes_and_belief_revisions_are_distinct(self):
        events = [
            {"kind": "event", "id": "renovation"},
            {"kind": "control", "id": "other"},
        ]
        belief = {
            "known_from": "2025-01-03",
            "start": "2025-01-10",
            "end": "2025-01-15",
            "places": ["East"],
            "customers": ["E01"],
            "products": ["S01"],
        }
        source = {
            "timestamp": "2025-01-04T11:00:00Z",
            "event": "renovation",
            "channel": "ai",
            "thread": "ai/rep_se/a",
            "speaker": "rep_se",
            "text": "old notes " * 16 + "shut through the 15th",
            "belief": belief,
            "revision": False,
        }
        update = dict(
            source,
            timestamp="2025-01-12T08:00:00Z",
            text="Later now | no date",
            revision=True,
            belief=dict(belief, known_from="2025-01-11", end=None),
        )
        reply = dict(update, speaker="assistant", text="When do you expect a new date?")
        result = "\n".join(
            incidents(
                events, [update, reply, source], {"rep_se": "Torin", "assistant": "AI"}
            )
        )
        self.assertIn("shut through the 15th”<br>**Belief** from 2025-01-03", result)
        self.assertIn(r"Later now \| no date”<br>**Revision** from 2025-01-11", result)
        self.assertIn("2025-01-10 through 2025-01-15", result)
        self.assertIn("no end given · East · E01 · S01", result)
        self.assertEqual(result.count("**Revision**"), 1)
        self.assertLess(result.index("**Belief**"), result.index("**Revision**"))
        self.assertIn("`other` | 0 | Never mentioned", result)
