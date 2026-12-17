# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy==2.4.4", "PyYAML==6.0.3"]
# ///
"""Run the purchase replay from the repository root. The project lives in tacitcast/."""

import subprocess
import sys
from pathlib import Path

sys.exit(subprocess.call([sys.executable, "demo.py", *sys.argv[1:]], cwd=Path(__file__).resolve().parent / "tacitcast"))
