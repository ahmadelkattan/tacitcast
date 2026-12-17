"""One isolated desk over JSON lines. No model key, file access or harness imports."""

import json
import sys

import numpy as np

from loop.pw4.desk import Desk


def guard():
    np.median([0.0])  # resolve the lazy numpy import before sealing the desk

    def block(event, args):
        if event in (
            "open",
            "import",
            "subprocess.Popen",
            "os.system",
        ) or event.startswith("socket."):
            raise PermissionError("The desk accepts messages only")

    sys.addaudithook(block)


def serve():
    guard()
    desk = None
    for line in sys.stdin:
        op, fields = json.loads(line)
        if op == "new":
            desk = Desk(**fields)
            reply = None
        else:
            reply = {
                "begin": desk.begin,
                "observe": desk.observe,
                "propose": desk.propose,
                "close": desk.close,
                "feedback": desk.feedback,
            }[op](**fields)
        print(json.dumps(reply, allow_nan=False), flush=True)


if __name__ == "__main__":
    serve()
