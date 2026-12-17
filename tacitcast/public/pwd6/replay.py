"""Development only. Check inputs and receipts, reproduce forecasts, then score in fresh processes."""

import os
import subprocess
import sys
from hashlib import sha256

from .inputs import BUILD, INPUT, ROOT
from .tape import manifest

FROZEN = {
    INPUT / "tasks.json": "3fdaed4620d4d7284cc793145b6703aeccda4a849b39965cdeec265aebf04b14",
    INPUT / "strict.json": "f4d6927726157e2da6aa6f4edcf1fd001778bbb27e8ee0fc553229409f162de7",
    BUILD / "pool.json": "211bd70bfcc19c4246cce2af5ee5355bf449594981903ca3451dfea4b00b96c8",
    INPUT / "thin1.json": "7fad05a677ffd1718cf7a90d264214bf45c05959f31107edaab25fd03b3c3032",
    INPUT / "thin2.json": "1ccb4cf1d6a4d0f206d71ed80ce5f7177c08ef10928c0c79d72e2a56bb4aba7c",
    INPUT.parent
    / "full/inputs/known.json": "4c824a775bf7e8cfba660c75ce73aee1615febbb87dc439714678272e0cfc264",
    BUILD / "colleague.json": "d8913b0cb11bee7fbca498692fa54593a94df123d7c45d4bfc1153e8018a8554",
}
WORKER = """
import sys, runpy
def audit(event,args):
    if event in {"socket.connect","socket.sendto","socket.getaddrinfo"}:
        raise PermissionError("offline")
sys.addaudithook(audit)
sys.argv = sys.argv[1:]
runpy.run_module("public.pwd6."+sys.argv[0],run_name="__main__")
"""


def verify():
    expected = (ROOT / "SHA256SUMS").read_text()
    if not expected or manifest() != expected:
        raise ValueError("Recording set changed")
    for p, d in FROZEN.items():
        if sha256(p.read_bytes()).hexdigest() != d:
            raise ValueError(f"{p} changed")


def main():
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("LLM_API_KEY", "OPENROUTER_API_KEY", "PUBLIC_MODEL_PYTHON")
    }
    env.update(
        HF_HUB_OFFLINE="1",
        TRANSFORMERS_OFFLINE="1",
        LLM_MODE="replay",
        CUDA_VISIBLE_DEVICES="",
    )
    for command in (
        "prepare",
        "screen",
        "screen --stream thin1",
        "screen --stream thin2",
        "funnel",
        "run",
        "sensitivity",
        "routing",
        "native",
        "analyze",
    ):
        print(command, flush=True)
        subprocess.run([sys.executable, "-c", WORKER, *command.split()], check=True, env=env)
        if command == "prepare":
            verify()
    verify()
    print("PWD6 development inputs, recordings, predictions and analysis match")


if __name__ == "__main__":
    main()
