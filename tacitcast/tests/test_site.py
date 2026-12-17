"""The two pages and the figures are drawn from the recorded files and work offline."""

import csv
import html
import json
import re
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import build_site
import plot_comparisons
import plot_preview
from evaluator.pw4.run import BRANCHES
from figures import loop, overview
from figures.architecture import PARTS

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
RESULTS = ROOT / "evaluator/pw4/results"
SCRIPTS = ("plot_loop.py", "plot_recovery.py", "plot_asking.py", "plot_comparisons.py", "plot_preview.py")
# Addresses outside the folder may only be links to the repository, its pages
# or a cited paper, and the SVG namespaces, which are names, not requests.
ALLOWED = (build_site.REPOSITORY, build_site.PAGES, "https://arxiv.org/", "http://www.w3.org/")
# What the next day's order book says of the last report in each group.
AGREES = {"in-time": True, "late": True, "silent": None, "wrong": False}
# Fields of a beat that quote words from the run.
QUOTED = ("plan", "message", "basis", "posting", "reply")


def page_data():
    text = (SITE / "data.js").read_text(encoding="utf-8")
    return json.loads(text[text.index("{") : text.rindex("}") + 1])


def strings(value):
    if isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)
    elif isinstance(value, str):
        yield value


def quoted(beat):
    for key in QUOTED:
        if isinstance(beat.get(key), dict) and beat[key].get("text"):
            yield beat[key]["text"]
    for reply in beat.get("replies") or ():
        yield reply["text"]
    question = beat.get("question")
    if isinstance(question, str):
        yield question
    elif isinstance(question, dict):
        yield question["text"]


class Build(unittest.TestCase):
    def test_pages_match_a_fresh_build(self):
        for path, data in build_site.outputs().items():
            with self.subTest(path=path.relative_to(ROOT).as_posix()):
                self.assertEqual(path.read_bytes(), data)

    def test_figures_match_their_scripts(self):
        for script in SCRIPTS:
            with self.subTest(script=script):
                run = subprocess.run(
                    [sys.executable, script, "--check"], cwd=ROOT, capture_output=True, text=True, check=False
                )
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_every_element_of_the_diagram_points_at_code(self):
        found = []

        def collect(value):
            if isinstance(value, dict):
                found.extend(value.get("code", ()))
                for item in value.values():
                    collect(item)
            elif isinstance(value, (list, tuple)):
                for item in value:
                    collect(item)

        for part in PARTS.values():
            self.assertTrue(part.refs, part.title)
            found.extend(part.refs)
        for name in ("STEPS", "RECORD", "AROUND", "EVALUATOR"):
            collect(getattr(loop, name))
        self.assertTrue(found)
        for path, symbol in found:
            with self.subTest(path=path, symbol=symbol):
                self.assertTrue((ROOT / path).is_file())
                loop.span(path, symbol)

    def test_both_diagram_layouts_and_mapping_cover_every_component(self):
        doc = (ROOT / "docs/architecture.md").read_text()
        for key, part in PARTS.items():
            self.assertIn(f"| {part.title} | {part.study} |", doc, key)
        for path in (SITE / "figures").glob("architecture*.svg"):
            drawn = set(re.findall(r'data-component="([^"]+)"', path.read_text()))
            self.assertEqual(drawn, set(PARTS), path.name)

    def test_overview_groups_each_component_once_in_all_layouts_and_previews(self):
        members = [key for *_, group in overview.MAP for key in group]
        self.assertCountEqual(members, PARTS.keys())
        self.assertIn(overview.mapping(), (ROOT / "docs/architecture.md").read_text())
        drawings = {
            path.name: path.read_text() for path in (SITE / "figures").glob("overview*.svg")
        }
        self.assertEqual(len(drawings), 4)
        for width, height, path in plot_preview.SIZES.values():
            drawings[path.name] = plot_preview.draw(width, height)
        for name, svg in drawings.items():
            with self.subTest(drawing=name):
                # The compact previews leave the evaluator note to the README and the page.
                stages = [k for k in overview.GROUPS if k != "evaluator" or not name.endswith(".png")]
                self.assertCountEqual(re.findall(r'data-stage="([^"]+)"', svg), stages)
                self.assertEqual(set(re.findall(r'data-actor="([^"]+)"', svg)), {"person", "model", "forecast"})
                self.assertEqual(svg.count('data-label="explained"'), 1)
                for stage in ET.fromstring(svg).iter("{http://www.w3.org/2000/svg}g"):
                    key = stage.get("data-stage")
                    if key is None:
                        continue
                    actors = [g.get("data-actor") for g in stage if g.tag == "{http://www.w3.org/2000/svg}g" and "data-actor" in g.attrib]
                    expected = list(overview.STEPS[key].actors) if key in overview.STEPS else []
                    self.assertEqual(actors, expected, key)
        for effect in (overview.EXPLAINED, *overview.EFFECTS):
            self.assertIn(effect.lower(), overview.DESCRIPTION.lower())

    def test_architecture_model_inputs_and_actors(self):
        self.assertEqual(PARTS["model"].detail, "TimesFM 2.5")
        self.assertEqual(PARTS["gift"].shape, PARTS["supplied"].shape)
        self.assertEqual(PARTS["gift"].detail, "Released Chronos-2 forecasts + supplied effects")
        self.assertEqual(PARTS["plan"].title, "Draft the plan")
        for path in (SITE / "figures").glob("architecture*.svg"):
            diagram = ET.parse(path)
            for key, expected in (("read", ["model"]), ("plan", []), ("model", ["forecast"]),
                                  ("owner", ["person"])):
                with self.subTest(drawing=path.name, part=key):
                    box = diagram.find(f".//{{*}}g[@data-component='{key}']")
                    self.assertIsNotNone(box)
                    self.assertEqual([g.get("data-actor") for g in box if "data-actor" in g.attrib], expected)
            text = path.read_text()
            self.assertNotIn('data-actor="code"', text)
            with_model = {
                g.get("data-component")
                for g in diagram.iter("{http://www.w3.org/2000/svg}g")
                if g.get("data-component") is not None
                and any(c.get("data-actor") == "model" for c in g if c.tag == "{http://www.w3.org/2000/svg}g")
            }
            self.assertEqual(with_model, {"miss", "extract", "read", "assistant"}, path.name)

    def test_overview_leads_the_readme_and_the_detail_lives_with_its_map(self):
        readme = (ROOT.parent / "README.md").read_text()
        intro = readme.split("## How the loop works", 1)[0]
        for suffix in ("", "-dark", "-narrow", "-narrow-dark"):
            self.assertIn(f"/overview{suffix}.svg", intro)
        self.assertNotIn("architecture.svg", readme)
        for section in ((ROOT / "docs/architecture.md").read_text(), (SITE / "findings.html").read_text()):
            caption = section.split("architecture.svg", 1)[1].split("Planning and replay", 1)[0]
            for term in ("TimesFM 2.5", "Chronos-2", "Chronos-Bolt Base", "TiRex", "licence"):
                self.assertIn(term, caption)

    def test_comparisons_are_the_recorded_development_results(self):
        gift, cik = plot_comparisons.supplied_panels()
        row = next(s for s in (ROOT / "docs/public-data.md").read_text().splitlines() if s.startswith("| Full |"))
        self.assertEqual([x for _, x in gift["rows"]], [float(v) for v in row.split("|")[4:8]])
        analysis = json.loads((ROOT / "public/acquisition/release/heldout-analysis.json").read_text())
        self.assertEqual(
            [x for _, x in cik["rows"]],
            [analysis["models"][key]["sCRPS"] for key in ("timesfm", "stack", "direct_none", "direct_gold")],
        )
        counts = json.loads((ROOT / "public/pwd6/results/summary.json").read_text())["coverage"]["strict"]
        for (_, better, worse, tied), key in zip(
            plot_comparisons.changes(), ("pwd4", "corroborated", "issuer"), strict=True
        ):
            arm = counts[key]
            self.assertEqual((better, worse, tied), (arm["helpful"], arm["harmful"], arm["tasks"] - arm["changes"]))

    def test_responsive_figures_published_in_both_themes(self):
        page = (SITE / "findings.html").read_text()
        readme = (ROOT.parent / "README.md").read_text()
        for name in ("architecture", "recovery", "supplied", "changes", "asking"):
            doc = "architecture" if name == "architecture" else "findings"
            guide = (ROOT / "docs" / f"{doc}.md").read_text()
            for theme in ("", "-dark"):
                if name in ("recovery", "asking"):
                    self.assertIn(f"docs/{name}{theme}.svg", readme)
                    self.assertIn(f"site/figures/{name}-narrow{theme}.svg", readme)
                self.assertIn(f"../site/figures/{name}-narrow{theme}.svg", guide)
                for size in ("", "-narrow"):
                    self.assertIn(f"figures/{name}{size}{theme}.svg", page)
        for theme in ("", "-dark"):
            for size in ("", "-narrow"):
                self.assertIn(f"figures/overview{size}{theme}.svg", page)


class Examples(unittest.TestCase):
    """Each example is a recorded branch, shown as recorded, in the stated order."""

    @classmethod
    def setUpClass(cls):
        cls.data = page_data()
        with (RESULTS / "decisions.csv").open(newline="", encoding="utf-8") as f:
            cls.rows = list(csv.DictReader(f))

    def test_intro_precedes_playback_and_uses_the_recorded_gap(self):
        page = (SITE / "index.html").read_text()
        self.assertRegex(page, r'<section [^>]*id="demo"[^>]* hidden>')
        intro = page.split('id="intro"', 1)[1].split('</section>', 1)[0]
        self.assertIn('id="start"', intro)
        self.assertIn('id="manual"', intro)
        gap = self.data["examples"][0]["beats"][0]
        for field in ("firm", "extra", "scheduled", "uncovered"):
            self.assertIn(str(gap[field]), intro)
        self.assertIn('href="#about"', page)

    def test_only_exact_repeats_after_the_second_example_are_fast(self):
        examples = self.data["examples"]
        previous = {}
        for i, example in enumerate(examples):
            current = {}
            for beat in example["beats"]:
                step = beat["step"]
                content = {k: v for k, v in beat.items() if k != "same"}
                current[step] = content
                self.assertEqual(beat["same"], i >= 2 and previous.get(step) == content, (i, step))
            previous = current
        # The late and silent replies look alike until the release. A
        # comparison only against the first example would miss this repeat.
        late, silent = examples[2:4]
        self.assertFalse(next(b for b in late["beats"] if b["step"] == "ask")["same"])
        self.assertTrue(next(b for b in silent["beats"] if b["step"] == "ask")["same"])

    def test_each_branch_once(self):
        examples = self.data["examples"]
        self.assertCountEqual([e["id"] for e in examples], BRANCHES.values())
        self.assertEqual([e["rank"] for e in examples], list(range(1, len(examples) + 1)))
        for e in examples:
            self.assertEqual(BRANCHES[e["case"]], e["id"])

    def test_order_follows_the_stated_rule(self):
        groups = list(AGREES)
        keys = [(groups.index(e["group"]), -e["net"]) for e in self.data["examples"]]
        self.assertEqual(keys, sorted(keys))
        self.assertEqual(self.data["examples"][-1]["group"], "wrong")
        page = html.unescape((SITE / "index.html").read_text(encoding="utf-8"))
        self.assertIn(self.data["rule"], page)

    def test_the_check_agrees_as_the_group_says(self):
        for e in self.data["examples"]:
            check = next(b for b in e["beats"] if b["step"] == "check")
            with self.subTest(example=e["id"]):
                self.assertIs(check["agrees"], AGREES[e["group"]])

    def test_outcomes_match_the_decisions(self):
        for e in self.data["examples"]:
            row = next(
                r for r in self.rows if r["case"] == e["case"] and r["arm"] == "pwd6" and r["week"] == "1"
            )
            after = next(b for b in e["beats"] if b["step"] == "after")
            with self.subTest(example=e["id"]):
                self.assertEqual(e["net"], int(row["net_vs_records"]))
                self.assertEqual(after["net"], int(row["net_vs_records"]))
                self.assertEqual(after["demand"], int(row["demand"]))
                self.assertEqual(after["cases"], int(row["cases"]))

    def test_second_bids_match_the_decisions(self):
        for e in self.data["examples"]:
            row = next(
                r for r in self.rows if r["case"] == e["case"] and r["arm"] == "pwd6" and r["week"] == "2"
            )
            later = next(b for b in e["beats"] if b["step"] == "next")
            with self.subTest(example=e["id"]):
                self.assertEqual(later["net"], int(row["net_vs_records"]))
                self.assertEqual(later["demand"], int(row["demand"]))
                self.assertEqual(later["cases"], int(row["cases"]))

    def test_words_are_quoted_from_the_traces(self):
        for e in self.data["examples"]:
            path = RESULTS / "trace" / f"{e['id']}.jsonl"
            events = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            releases = [event for event in events if event["step"] == "release"]
            self.assertEqual(e["beats"][0]["decision_day"], build_site.weekday(releases[0]["at"]))
            self.assertEqual(e["beats"][-1]["release_at"], build_site.hour(releases[-1]["at"]))
            recorded = set(strings(events))
            shown = [text for beat in e["beats"] for text in quoted(beat)]
            self.assertTrue(shown)
            for text in shown:
                with self.subTest(example=e["id"], text=text[:40]):
                    self.assertIn(text, recorded)

    def test_scope_is_the_recorded_scope(self):
        summary = json.loads((RESULTS / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(self.data["scope"], summary["scope"])


class Offline(unittest.TestCase):
    """The pages open from a folder: every resource is a file beside them."""

    def test_only_known_outside_addresses(self):
        for path in sorted(SITE.rglob("*")):
            if path.suffix not in {".html", ".js", ".css", ".svg"}:
                continue
            text = path.read_text(encoding="utf-8")
            for url in re.findall(r"https?://[^\s\"'<>)]+", text):
                with self.subTest(file=path.relative_to(SITE).as_posix(), url=url):
                    self.assertTrue(url.startswith(ALLOWED), url)

    def test_resources_are_local_files(self):
        for page in ("index.html", "findings.html"):
            text = (SITE / page).read_text(encoding="utf-8")
            resources = re.findall(r'<(?:img|script|source)[^>]*\ssrcset?="([^"]+)"', text)
            resources += re.findall(r'<link[^>]*\shref="([^"]+)"', text)
            local = re.findall(r'<a[^>]*\shref="([^"#]+)', text)
            for ref in resources + [r for r in local if not r.startswith(("http://", "https://"))]:
                with self.subTest(page=page, ref=ref):
                    self.assertFalse(ref.startswith(("http:", "https:", "//")), ref)
                    self.assertTrue((SITE / ref).exists(), ref)
        css = (SITE / "site.css").read_text(encoding="utf-8")
        for ref in re.findall(r"url\(([^)]+)\)", css):
            ref = ref.strip("'\"")
            if ref.startswith("data:"):
                continue
            with self.subTest(ref=ref):
                self.assertFalse(ref.startswith(("http:", "https:", "//")), ref)
                self.assertTrue((SITE / ref).exists(), ref)

    def test_scripts_make_no_requests(self):
        for path in SITE.glob("*.js"):
            text = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                for call in ("fetch(", "XMLHttpRequest", "import(", "WebSocket", "sendBeacon"):
                    self.assertNotIn(call, text)

    def test_preview_image_is_published_with_the_pages(self):
        page = (SITE / "index.html").read_text(encoding="utf-8")
        image = re.search(r'<meta property="og:image" content="([^"]+)"', page).group(1)
        self.assertTrue(image.startswith(build_site.PAGES))
        self.assertTrue((SITE / image[len(build_site.PAGES) :]).is_file())


if __name__ == "__main__":
    unittest.main()
