"""Small offline MCP resources server for two published, read-only record snapshots.

Run as a standalone stdio process. There is deliberately no filesystem URI,
action, network transport, hidden bid script or evaluation dependency.
"""

import json
import sys
from pathlib import Path

PROTOCOL = "2025-11-25"
FOLDER = Path(__file__).resolve().parents[1] / "recordings" / "pw4" / "snapshots"
URIS = {
    "record://south/2025-11-03/confirmation": "confirmation",
    "record://south/2025-11-03/replacement": "replacement",
}


def resources():
    return [
        {
            "uri": uri,
            "name": name,
            "mimeType": "application/json",
            "description": "Fictional S01 J01 owner record through Monday 16:00 UTC. Alternative histories.",
        }
        for uri, name in URIS.items()
    ]


def failure(identifier, code, message):
    return {
        "jsonrpc": "2.0",
        "id": identifier,
        "error": {"code": code, "message": message},
    }


class Server:
    def __init__(self):
        self.initialized = self.ready = False

    def request(self, packet):
        if (
            not isinstance(packet, dict)
            or packet.get("jsonrpc") != "2.0"
            or not isinstance(packet.get("method"), str)
        ):
            return failure(None, -32600, "Invalid request")
        method = packet["method"]
        if "id" not in packet:
            if method == "notifications/initialized" and self.initialized:
                self.ready = True
            return None
        identifier, params = packet["id"], packet.get("params", {})
        if type(identifier) not in (str, int):
            return failure(None, -32600, "Invalid request id")
        if not isinstance(params, dict):
            return failure(identifier, -32602, "Invalid parameters")
        if method == "initialize" and not self.initialized:
            self.initialized = True
            result = {
                "protocolVersion": PROTOCOL,
                "capabilities": {"resources": {}},
                "serverInfo": {"name": "south-record", "version": "1.0.0"},
            }
        elif method == "ping":
            result = {}
        elif not self.ready:
            return failure(identifier, -32002, "Initialize first")
        elif method == "resources/list":
            result = {"resources": resources()}
        elif method == "resources/read":
            uri = params.get("uri")
            if not isinstance(uri, str) or uri not in URIS:
                return failure(identifier, -32002, "Unknown record")
            # URI lookup uses only fixed filenames. No free-form path input.
            path = FOLDER / (URIS[uri] + ".json")
            if path.is_symlink() or not path.is_file():
                return failure(identifier, -32002, "Record unavailable")
            result = {
                "contents": [
                    {
                        "uri": uri,
                        "mimeType": "application/json",
                        "text": path.read_text("utf-8"),
                    }
                ]
            }
        else:
            return failure(identifier, -32601, "Unsupported method")
        return {"jsonrpc": "2.0", "id": identifier, "result": result}


def main():
    server = Server()
    for line in sys.stdin.buffer:
        try:
            answer = server.request(json.loads(line))
        except (ValueError, RecursionError):
            answer = failure(None, -32700, "Invalid JSON")
        if answer is not None:
            print(json.dumps(answer, allow_nan=False), flush=True)


if __name__ == "__main__":
    main()
