"""Contract tests for the document-only people and controlled chat variant."""

import unittest
from itertools import chain

from loop.types import Source
from public.acquisition.people import Directory, chat, check_chat, role
from public.data import ARCHIVE, cohort

FILES = (
    Source("a", "Bank ATM K-17. On January 6, 2021, cash withdrawals fell by 90%."),
    Source("b", "Bank ATM K-17. On January 6, 2024, cash withdrawals fell by 25%."),
    Source("c", "Bank ATM K-11. On 2024-01-06 all cash withdrawals stopped."),
    Source("d", "The bus route through Jasper Hill was closed. Traffic was down 20%."),
    Source("e", "Meteorological weather report. Solar irradiance did not rise."),
)
QUERY = "K-17 number of cash withdrawals 2024-01-01 to 2024-01-10. What changed?"


class PeopleTest(unittest.TestCase):
    def test_assignment_does_not_depend_on_file_order(self):
        office = Directory(FILES)
        shuffled = Directory(reversed(FILES))
        self.assertEqual(office.roster, shuffled.roster)
        self.assertEqual(office.holdings, shuffled.holdings)
        self.assertCountEqual(chain.from_iterable(office.holdings.values()), "abcde")
        self.assertEqual(
            {job for _, job in office.roster}, {"banking", "transport", "weather"}
        )
        self.assertEqual(role("Maintenance log. Repair complete."), "maintenance")
        self.assertEqual(role("Uncategorized"), "operations")
        with self.assertRaises(ValueError):
            Directory([FILES[0], FILES[0]])

    def test_correct_date_and_identifier_bounded_verbatim_reply(self):
        for files in (FILES, tuple(reversed(FILES)), FILES[:3]):
            office = Directory(files)
            teller = next(p for p, job in office.roster if job == "banking")
            self.assertEqual(office.answer(teller, QUERY), FILES[1])
            self.assertEqual(office.audit[0]["source"], "b")
        office = Directory(FILES[:1])
        self.assertIsNone(
            office.answer(office.roster[0][0], QUERY.replace("K-17", "K-11"))
        )
        # No clipping a long sentence (or a number at the limit) to fit.
        long = Directory([Source("one", "traffic " + "x" * 490 + " 120%")])
        self.assertIsNone(long.answer(long.roster[0][0], "traffic"))

    def test_wrong_recipient_spends_a_tap_and_limits_survive_audit_changes(self):
        office = Directory(FILES, budget=2)
        jobs = {job: p for p, job in office.roster}
        # Never route a question to a different person's matching file.
        self.assertIsNone(office.answer(jobs["transport"], QUERY))
        self.assertIsNone(office.audit[-1]["source"])
        self.assertEqual(office.audit[-1]["cost_taps"], 1)
        with self.assertRaisesRegex(ValueError, "already interrupted"):
            office.answer(jobs["transport"], "traffic")
        self.assertEqual(office.answer(jobs["banking"], QUERY), FILES[1])
        office.audit.clear()
        with self.assertRaisesRegex(ValueError, "budget"):
            office.answer(jobs["weather"], "weather")
        with self.assertRaisesRegex(ValueError, "budget"):
            Directory(FILES, budget=0).answer(jobs["banking"], QUERY)
        for invalid in (-1, 0.1, True):
            with self.assertRaises(ValueError):
                Directory(FILES, budget=invalid)

    def test_chat_detects_changed_negation_entity_date_size_and_claims(self):
        text = (
            "Unit Echo-6 was not closed on 2025-01-01 10:30:00. "
            "Sales fell by approximately 12.5%.\nA later shutdown remains unlikely."
        )
        rendered = chat(text)
        self.assertEqual(chat(text), rendered)
        self.assertIn("wasn't closed", rendered)
        self.assertIn("about 12.5%", rendered)
        for old, new in [
            ("Echo-6", "Echo-9"),
            ("2025", "2024"),
            ("10:30", "10:31"),
            ("12.5%", "25%"),
            ("wasn't", "was"),
            ("unlikely", "likely"),
            ("fell", "rose"),
            ("about", "exactly"),
            ("\nA later shutdown remains unlikely.", ""),
            ("closed", "closed due to a power outage"),
        ]:
            with self.subTest(edit=old), self.assertRaises(ValueError):
                check_chat(text, rendered.replace(old, new))
        with self.assertRaises(ValueError):
            check_chat(text, rendered + "\nNow repaired.")


@unittest.skipUnless(ARCHIVE.is_file(), "optional Dr-CiK archive")
class DesignPeopleTest(unittest.TestCase):
    def test_chat_and_local_answer_provenance_across_design(self):
        for row in cohort("design"):
            series = row.task
            directory = Directory(row.messages, budget=len(row.messages))
            files = {s.id: s.text for s in row.messages}
            self.assertCountEqual(
                chain.from_iterable(directory.holdings.values()), files.keys()
            )
            for text in files.values():
                chat(text)  # includes the independent span check
            for person, _ in directory.roster:
                query = f"{series.entity} {series.variable} {series.future[0]} to {series.future[-1]}"
                reply = directory.answer(person, query)
                if reply is not None:
                    self.assertIn(reply.id, directory.holdings[person])
                    self.assertIn(reply.text, files[reply.id])
                    self.assertTrue(0 < len(reply.text) <= 500)
