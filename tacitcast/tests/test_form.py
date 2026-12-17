"""The write tool, the card and the stand-in assistant: what each one can see and say."""

import ast
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

from loop import form
from loop.types import Source
from public.pwd4 import assistant, person
from tests.test_ledger import hourly

LOOP = Path(__file__).resolve().parent.parent / "loop"
BASE = {
    "series": "S1", "subject_words": "Sentinel-P12", "what": "higher", "claim_words": "Load is higher on Monday.",
    "status": "scheduled", "start_words": "Monday",
}
WRAPPED = {
    "fields": {"tool": "forecast_note", "fields": BASE},
    "params": {"tool": "forecast_note", "params": BASE},
    "json string": {"name": "forecast_note", "arguments": json.dumps(BASE)},
    "named": {"forecast_note": BASE},
    "function": {"type": "function", "function": {"name": "forecast_note", "arguments": BASE}},
}
PLACED = {
    "notes": {"notes": [BASE]},
    "tool_calls": {"tool_calls": [BASE]},
    "calls": {"calls": [BASE]},
    "json": {"json": {"reply": "ok", "notes": [BASE]}},
    "one call": {"notes": BASE},
}
BANNED = {"target", "targets", "label", "labels", "role", "roles"}


class Recorder:
    def __init__(self):
        self.calls = []

    def request(self, stage, instruction, data, **kw):
        self.calls.append((stage, instruction, data, kw))
        return {"notes": []}


class FormTest(unittest.TestCase):
    def test_the_tool_has_a_name_a_description_and_fields(self):
        t = form.tool()
        self.assertEqual(set(t), {"name", "description", "fields"})
        self.assertEqual(t["name"], "forecast_note")

    def test_the_card_shows_the_series_without_its_history(self):
        series = hourly([1234.5 + i for i in range(168)])
        card = form.card(series)
        self.assertEqual(set(card), {"id", "name", "about", "readings", "forecast", "wanted", "open_questions"})
        text = json.dumps(card)
        for value in series.history:
            self.assertNotIn(str(value), text)
        self.assertEqual(set(card["forecast"].values()), {series.future[0], series.future[-1]})
        self.assertEqual(len(card["forecast"]), 2)

    def test_parse_cleans_one_call(self):
        n = form.parse({"what": " stops ", "claim_words": "  closed  ", "bogus": "x", "size": "1,200"}, "o")
        self.assertEqual(n.what, "stops")
        self.assertEqual(n.claim_words, "closed")
        self.assertEqual(n.size, 1200.0)
        self.assertEqual(n.origin, "o")
        self.assertFalse(hasattr(n, "bogus"))
        self.assertIsNone(form.parse({"what": "stops", "claim_words": "c", "size": "a lot"}).size)
        self.assertIsNone(form.parse("not a dict"))
        self.assertIsNone(form.parse(["what"]))

    def test_notes_keeps_at_most_eight_and_stamps_the_origin(self):
        call = {"what": "stops", "claim_words": "closed"}
        reply = {"notes": [call, "junk", 5] + [call] * 12}
        out = form.notes(reply, "text-7")
        self.assertEqual(len(out), 8 - 2)
        self.assertTrue(all(n.origin == "text-7" for n in out))
        self.assertEqual(len(form.notes({"notes": [call] * 12}, "t")), 8)
        self.assertEqual(form.notes({"notes": "x"}, "t"), [])

    def test_the_assistant_gets_only_its_roles_inputs(self):
        series = hourly([1234.5 + i for i in range(168)])
        client = Recorder()
        assistant.fill(series, Source("id1", "some text"), client)
        ((stage, _, data, _),) = client.calls
        self.assertEqual(stage, "fill")
        self.assertEqual(set(data), {"tool", "tracking", "shared_text"})
        self.assertEqual(data["shared_text"], "some text")
        text = json.dumps(data)
        for value in series.history:
            self.assertNotIn(str(value), text)


class AnswerToolTest(unittest.TestCase):
    def test_the_answer_tool_is_a_name_a_description_and_a_schema(self):
        t = form.answer_tool()
        self.assertEqual(set(t), {"name", "description", "input_schema"})
        self.assertEqual(t["name"], "forecast_answer")
        schema = t["input_schema"]
        self.assertEqual((schema["type"], schema["required"]), ("object", ["series", "answers", "reply"]))
        self.assertEqual(schema["properties"]["reply"]["enum"], ["yes", "partly", "no", "unsure"])
        self.assertEqual(schema["properties"]["what"]["enum"], list(form.WHAT))
        self.assertTrue(all(p["type"] == "string" and p["description"] for p in schema["properties"].values()))
        json.dumps(t)

    def test_partly_is_read_as_a_reply(self):
        (n,) = form.notes({"notes": [{"answers": "F3", "reply": "Partly"}]}, "person:F3")
        self.assertEqual((n.answers, n.reply), ("F3", "partly"))

    def test_the_relay_shows_one_tool_and_only_the_question_and_the_answer(self):
        series = hourly([1234.5 + i for i in range(168)])
        question = {"id": "F3", "question": "Is that right?", "worth": 0.5, "missing": "confirmation", "event": {"secret": 1}}
        for own, name in ((True, "forecast_answer"), (False, "forecast_note")):
            with self.subTest(own_tool=own):
                client = Recorder()
                assistant.relay(series, question, "Yes.", client, own_tool=own)
                ((_, _, data, _),) = client.calls
                self.assertEqual(set(data), {"tool", "tracking", "shared_text"})
                self.assertEqual(data["tool"]["name"], name)
                self.assertEqual(data["tracking"]["open_questions"], [{"id": "F3", "question": "Is that right?"}])
                text = json.dumps(data)
                self.assertNotIn("secret", text)
                self.assertNotIn("worth", text)
                for value in series.history:
                    self.assertNotIn(str(value), text)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()[:16]


class NoteToolVersionsTest(unittest.TestCase):
    """Version 3 is what round 7 publishes. Version 2 is kept as it was, so earlier rounds replay."""

    def test_what_earlier_rounds_showed_cannot_change_by_accident(self):
        # A recorded reply is found by the request that asked for it, so one changed word here loses every replay.
        series = hourly()
        self.assertEqual(digest(form.tool()), "187a2b719008aacb")
        self.assertEqual(digest(form.tool(answering=True)), "3445062c6ab46352")
        self.assertEqual(digest(form.answer_tool()), "bb2abd60f31b9fdd")
        self.assertEqual(digest(form.card(series)), "980bd04bed0efbf6")
        self.assertEqual(form.tool(), form.tool(version=2))
        self.assertEqual(form.card(series), form.card(series, version=2))

    def test_version_three_is_a_name_a_description_and_a_schema(self):
        t = form.tool(version=3)
        self.assertEqual(set(t), {"name", "description", "input_schema"})
        self.assertEqual((t["name"], t["description"]), (form.NAME, form.DESCRIPTION))
        schema = t["input_schema"]
        self.assertEqual((schema["type"], schema["required"]), ("object", ["series", "what", "claim_words", "status"]))
        self.assertEqual(schema["properties"]["what"]["enum"], list(form.WHAT))
        self.assertEqual(schema["properties"]["status"]["enum"], list(form.STATUS))
        self.assertEqual(schema["properties"]["size_means"]["enum"], list(form.MEANS))
        self.assertTrue(all(p["type"] == "string" and p["description"] for p in schema["properties"].values()))
        json.dumps(t)

    def test_version_three_has_no_field_that_nothing_reads(self):
        shown = set(form.tool(version=3)["input_schema"]["properties"])
        self.assertFalse(shown & {"topic_words", "size", "confidence", "answers", "reply"})
        source = (LOOP / "ledger.py").read_text(encoding="utf-8")
        for name in shown - {"series"}:
            self.assertIn(f"note.{name}", source, f"the record never reads {name}")

    def test_version_three_says_what_stops_and_lasting_mean(self):
        fields = form.tool(version=3)["input_schema"]["properties"]
        self.assertIn("the tracked series itself is at zero", fields["what"]["description"])
        self.assertIn("that is 'lower'", fields["what"]["description"])
        self.assertIn("permanently", fields["end_words"]["description"])

    def test_the_card_of_version_three_also_wants_one_off_events_in_the_readings(self):
        series = hourly()
        old, new = form.card(series)["wanted"], form.card(series, version=3)["wanted"]
        self.assertEqual(new[: len(old)], old)
        self.assertEqual(len(new), len(old) + 1)
        self.assertIn("one-off events inside the reading window", new[-1])

    def test_the_assistant_is_shown_the_version_it_is_given(self):
        series = hourly()
        for version in form.VERSIONS:
            with self.subTest(version=version):
                client = Recorder()
                assistant.fill(series, Source("t", "A text."), client, tool=version)
                ((_, _, data, _),) = client.calls
                self.assertEqual(data["tool"], form.tool(version=version))
                self.assertEqual(data["tracking"], form.card(series, version=version))

    def test_a_call_in_the_shape_of_version_three_is_read(self):
        call = {k: v for k, v in BASE.items() if k in form.NOTE_FIELDS}
        note = form.parse(call, "t")
        self.assertIsNotNone(note)
        self.assertEqual((note.what, note.status, note.topic_words, note.size, note.confidence), (BASE["what"], BASE["status"], "", None, None))


class ShapeTest(unittest.TestCase):
    def test_a_choice_written_as_a_one_entry_table_is_read(self):
        want = form.parse(BASE, "t")
        self.assertEqual(form.parse({**BASE, "what": {"higher": True}}, "t"), want)
        self.assertEqual(form.parse({**BASE, "status": {"scheduled": True}}, "t"), want)

    def test_a_choice_in_a_list_another_case_or_with_a_space_is_read(self):
        want = form.parse(BASE, "t")
        self.assertEqual(form.parse({**BASE, "what": ["higher"]}, "t"), want)
        self.assertEqual(form.parse({**BASE, "what": "Higher"}, "t"), want)
        self.assertEqual(form.parse({**BASE, "what": "readings wrong"}, "t").what, "readings_wrong")

    def test_a_one_key_table_with_no_value_names_the_choice(self):
        self.assertEqual(form.parse({**BASE, "what": {"higher": None}}, "t").what, "higher")
        self.assertIsNone(form.parse({**BASE, "what": {"stops": "", "higher": "", "lower": ""}}, "t"))

    def test_a_call_wrapped_under_any_name_is_unwrapped(self):
        want = form.parse(BASE, "t")
        self.assertIsNotNone(want)
        for name, call in WRAPPED.items():
            with self.subTest(wrapper=name):
                self.assertEqual(form.parse(call, "t"), want)

    def test_notes_are_found_wherever_the_reply_puts_them(self):
        want = form.parse(BASE, "t")
        for name, reply in PLACED.items():
            with self.subTest(place=name):
                self.assertEqual(form.notes(reply, "t"), [want])

    def test_strict_reads_only_the_plain_shape(self):
        want = form.parse(BASE, "t")
        self.assertEqual(form.parse(BASE, "t", strict=True), want)
        self.assertEqual(form.notes(PLACED["notes"], "t", strict=True), [want])
        variants = [{**BASE, "what": {"higher": True}}, *WRAPPED.values()]
        for call in variants:
            with self.subTest(call=call):
                self.assertIsNone(form.parse(call, "t", strict=True))
        for name, reply in PLACED.items():
            if name != "notes":
                with self.subTest(place=name):
                    self.assertEqual(form.notes(reply, "t", strict=True), [])

    def test_what_cannot_be_read_is_counted(self):
        bad = {**BASE, "what": {"stops": "", "higher": ""}}
        self.assertEqual(form.unread({"notes": [BASE, bad]}), 1)
        wrapped = {"notes": [WRAPPED["fields"]]}
        self.assertEqual(form.unread(wrapped, strict=True), 1)
        self.assertEqual(form.unread(wrapped, strict=False), 0)

    def test_a_text_field_given_as_a_one_item_list_is_unwrapped(self):
        self.assertEqual(form.parse({**BASE, "start_words": ["Monday"]}, "t").start_words, "Monday")
        self.assertEqual(form.parse({**BASE, "start_words": ["Monday", "Tuesday"]}, "t").start_words, "")


class PersonRoleTest(unittest.TestCase):
    """The stand-in person: one question, their own papers, and nothing of the series' values or of the record."""

    QUESTION = {"id": "F3", "question": "Is that right?", "worth": 0.5, "missing": "confirmation", "event": {"secret": 1}}

    def ask(self, **how):
        series = hourly([1234.5 + i for i in range(168)])
        client = Recorder()
        words, kind = person.answer(series, self.QUESTION, [Source("a", "my own paper")], [Source("b", "a look-alike paper")], client, **how)
        return series, client.calls, words, kind

    def test_the_person_is_shown_the_question_and_their_own_papers(self):
        series, ((stage, _, data, _),), words, kind = self.ask()
        self.assertEqual((stage, kind, words), ("reply", "own", "I don't know."))  # the recorder returns no answer
        self.assertEqual(set(data), {"tracking", "question", "my_documents"})
        self.assertEqual(data["question"], "Is that right?")
        self.assertEqual(data["my_documents"], ["my own paper"])
        self.assertEqual(set(data["tracking"]), {"name", "about", "readings", "forecast"})
        text = json.dumps(data)
        for value in series.history:
            self.assertNotIn(str(value), text)
        for hidden in ("secret", "worth", "look-alike"):
            self.assertNotIn(hidden, text)

    def test_a_confused_person_answers_from_the_other_papers_and_only_from_them(self):
        _, ((_, _, data, _),), _, kind = self.ask(confused=1.0)
        self.assertEqual((kind, data["my_documents"]), ("confused", ["a look-alike paper"]))

    def test_a_silent_person_is_not_asked_at_all(self):
        _, calls, words, kind = self.ask(silent=1.0)
        self.assertEqual((calls, words, kind), ([], "I don't know.", "silent"))

    def test_in_a_strict_world_the_person_holds_only_papers_written_in_time(self):
        with tempfile.TemporaryDirectory() as folder:
            inputs = Path(folder) / "inputs"
            inputs.mkdir()
            (inputs / "true.json").write_text(json.dumps([["early", "late"]]))
            (inputs / "known.json").write_text(json.dumps([["early"]]))
            read = lambda path: json.loads(Path(path).read_text())
            pool = {"early": "written before the forecast", "late": "written after it began", "other": "a look-alike paper"}
            series = hourly()
            for world, mine in (("strict", ["written before the forecast"]), ("own", ["written before the forecast", "written after it began"])):
                client = Recorder()
                person.Desk(folder, world, pool, read).answer(0, series, self.QUESTION, ["early", "late", "other"], client)
                ((_, _, data, _),) = client.calls
                self.assertEqual(data["my_documents"], mine, world)


class SideTest(unittest.TestCase):
    def test_the_loops_new_modules_stay_on_their_side(self):
        allowed = set(sys.stdlib_module_names) | {"numpy", "loop"}
        for name in ("form", "ledger", "when", "amount"):
            path = LOOP / f"{name}.py"
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    roots = [a.name.split(".")[0] for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    roots = ["loop"] if node.level else [(node.module or "").split(".")[0]]
                else:
                    roots = []
                for root in roots:
                    self.assertIn(root, allowed, f"{path.name} imports {root}")
                if isinstance(node, ast.Name):
                    self.assertNotIn(node.id, BANNED, f"{path.name} uses {node.id}")
                if isinstance(node, ast.Attribute):
                    self.assertNotIn(node.attr, BANNED, f"{path.name} uses .{node.attr}")


if __name__ == "__main__":
    unittest.main()
