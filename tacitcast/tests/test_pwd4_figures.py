import json
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from public.pwd4 import figures

ROOT = Path(__file__).resolve().parents[1]
DEVELOPMENT = ROOT / "public" / "pwd4" / "results" / "development.json"
LOCKED = ROOT / "public" / "pwd4" / "results" / "final" / "locked.json"
COMMITTED = ROOT / "public" / "pwd4" / "figures"


class Pwd4FiguresTests(unittest.TestCase):
    def test_the_committed_charts_are_what_the_code_builds(self):
        for name, text in figures.build().items():
            path = COMMITTED / name
            self.assertTrue(path.exists(), name)
            self.assertEqual(path.read_text(encoding="utf-8"), text, name)

    def test_each_chart_is_well_formed(self):
        for name, text in figures.build().items():
            root = ET.fromstring(text)
            self.assertTrue(root.tag.endswith("svg"), name)

    def test_the_charts_show_the_numbers_in_the_result_files(self):
        dev = json.loads(DEVELOPMENT.read_text())
        locked = json.loads(LOCKED.read_text())
        built = figures.build()

        def share(data, arm):
            return f"{100 * data['arms'][arm]['share_of_stack_gain']:.1f}%"

        self.assertIn(share(locked, "strict-r7:asked2"), built["worlds.svg"])
        self.assertIn(share(locked, "own-r7:asked2"), built["rounds.svg"])
        self.assertIn(share(dev, "own-r7:asked2"), built["rounds.svg"])

    def test_building_twice_gives_the_same_bytes(self):
        self.assertEqual(figures.build(), figures.build())


if __name__ == "__main__":
    unittest.main()
