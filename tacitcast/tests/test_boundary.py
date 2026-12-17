"""Install a process-local audit hook before any project imports."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class BoundaryTest(unittest.TestCase):
    def test_build_and_consumers_cannot_read_answers(self):
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run([sys.executable, "-c", GUARD, directory], check=True)

    def test_runtime_modules_do_not_depend_on_the_generator(self):
        import ast

        for path in map(
            Path,
            [
                "sources.py",
                "allocation_book.py",
                "trust.py",
                "facts.py",
                "routes.py",
                "history.py",
                "forecast.py",
                "plan.py",
                "scoring.py",
                "replay.py",
            ],
        ):
            tree = ast.parse(path.read_text())
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom):
                    self.assertNotIn(node.module.split(".")[0], {"company", "build", "evaluator"})
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn(
                            alias.name.split(".")[0], {"company", "build", "evaluator"}
                        )
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    self.assertNotIn("truth", node.value)
                    self.assertNotIn("settings.yaml", node.value)


GUARD = """
import os
from pathlib import Path
import sys

reads = []
def guard(event, args):
    if event == 'open':
        path, mode, flags = args
        if isinstance(path, (str, bytes)) and 'truth' in Path(os.fsdecode(path)).parts:
            if flags & os.O_ACCMODE != os.O_WRONLY:
                reads.append(str(path))
                raise PermissionError('Evaluator access only')

sys.addaudithook(guard)
from build import build
from sources import load_tables
from trust import reconcile

root = Path(sys.argv[1])
build(root)
tables = load_tables(root / 'data')
reconcile(tables, root / 'data')
from replay import replay
from forecast import forecast
from plan import plan
assert len(plan(forecast(tables, '2025-02-23'))) == 40
assert next(replay(tables)).score.cost > 0
assert not reads, reads
# Positive control. A read attempt, even before a file exists, must trip the hook.
try:
    sys.audit('open', str(root / 'truth' / 'probe'), 'r', os.O_RDONLY)
except PermissionError:
    pass
assert len(reads) == 1
"""
