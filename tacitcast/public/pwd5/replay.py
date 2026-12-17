"""One offline sequence. Verify the archive and rebuild only development and local draft artifacts."""

import os
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

from .tape import ROOT

COMMANDS = (
    "prepare",
    "forecast",
    "forecast --thin 1",
    "forecast --thin 2",
    "forecast --draft",
    "draft",
    "collect",
    "collect --native",
    "review",
    "oracle",
    "evaluate --check",
    "audit",
)

WORKER = """
import runpy,sys
def audit(event,args):
    if event in ("socket.connect","socket.getaddrinfo","socket.sendto"):
        raise PermissionError("offline replay")
sys.addaudithook(audit)
sys.argv = sys.argv[1:]
runpy.run_module("public.pwd5."+sys.argv[0],run_name="__main__")
"""


def manifest():
    files = sorted(p for p in ROOT.rglob("*") if p.is_file() and p.name != "SHA256SUMS")
    return "".join(f"{sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT)}\n" for p in files)


def verify():
    expected = (ROOT / "SHA256SUMS").read_text()
    if not expected or manifest() != expected:
        raise ValueError("PWD5 recording set differs")
    return len(expected.splitlines())


def main():
    env = {k: v for k, v in os.environ.items() if k not in ("LLM_API_KEY", "OPENROUTER_API_KEY")}
    env.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", CUDA_VISIBLE_DEVICES="", LLM_MODE="replay")
    if not Path("build/pwd4/human/inputs/pooled.json").exists():
        raise FileNotFoundError("Prepare development and draft inputs first. See public/pwd5/README.md")
    print("verified", verify(), "recording files", flush=True)
    for command in COMMANDS:
        print(command, flush=True)
        subprocess.run([sys.executable, "-c", WORKER, *command.split()], check=True, env=env)
    print("verified", verify(), "recording files after offline replay")


if __name__ == "__main__":
    main()
