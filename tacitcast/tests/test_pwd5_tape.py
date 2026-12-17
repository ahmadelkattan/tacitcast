"""Simulated PWD5 traffic only. No shell credential or network access."""

import io
import json
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from threading import Event
from unittest.mock import patch

import llm
from public.pwd5 import tape


def response(content='{"okay":true}', *, calls=None, cost=0.0001):
    return io.BytesIO(
        llm._encode(
            {
                "choices": [{"message": {"content": content, "tool_calls": calls}}],
                "usage": {"cost": cost, "prompt_tokens": 40, "completion_tokens": 7},
                "extra": "never saved",
            }
        )
    )


class TapeTest(unittest.TestCase):
    def setUp(self):
        tree = Path(self.enterContext(tempfile.TemporaryDirectory(dir=Path.cwd())))
        self.enterContext(patch.object(tape, "ROOT", tree / "recordings"))
        self.enterContext(patch.object(tape, "BUILD", tree / "build"))
        self.key = "simulated credential"
        self.getenv = self.enterContext(patch.object(tape, "getenv", return_value=self.key))
        self.send = self.enterContext(patch.object(llm, "urlopen", side_effect=lambda *a, **k: response()))

    def test_exact_record_replay_and_missing_draw(self):
        args = ("read/dated", "Test instruction", {"note": "Test input"})
        with tape.Tape(record=True) as writer:
            self.assertEqual(writer.request(*args), {"okay": True})
            self.assertEqual(writer.request(*args), {"okay": True})
            self.assertEqual(writer.spent, 0.0001)
        self.send.assert_called_once()
        self.getenv.assert_called_once_with("OPENROUTER_API_KEY")
        request = self.send.call_args.args[0]
        self.assertEqual(request.full_url, llm.OPENROUTER + "/chat/completions")
        self.assertEqual(request.get_header("Authorization"), f"Bearer {self.key}")
        body = json.loads(request.data)
        self.assertEqual(body["model"], tape.STACK_MODEL)
        self.assertEqual(body["provider"]["max_price"], tape.PRICES[tape.STACK_MODEL])
        self.assertEqual(body["reasoning"], {"enabled": False})
        path = tape.ROOT / args[0] / "archive.jsonl"
        archive = path.read_text()
        for value in (self.key, "never saved", "Test input", "Test instruction"):
            self.assertNotIn(value, archive)
        digest, row = json.loads(archive)
        self.assertEqual(digest, sha256(request.data).hexdigest())
        self.assertEqual([row["prompt_tokens"], row["completion_tokens"]], [40, 7])
        self.assertEqual(llm._cached(path.with_name(digest + ".json")), row)
        self.send.side_effect = self.getenv.side_effect = AssertionError("offline")
        offline = tape.Tape()
        self.assertEqual(offline.spent, 0.0001)
        self.assertEqual(offline.request(*args), {"okay": True})
        for change in ({"sample": 1}, {"tokens": 701}, {"strong": True}):
            with self.assertRaises(FileNotFoundError):
                offline.request(*args, **change)
        self.assertEqual(path.read_text(), archive)

    @patch.object(tape, "_EXCLUDED", tape._exclusion(["qorvex"]))
    def test_native_calls_and_output_scrubbing(self):
        word = "QoRvEx"
        native = [{"type": "function", "function": {"name": "note", "parameters": {"type": "object"}}}]
        calls = [
            {"function": {"name": "note", "arguments": json.dumps({"what": s})}}
            for s in ("first", "pre" + word + "new")
        ]
        self.send.side_effect = [response(None, calls=calls), response("ignored")]
        with tape.Tape(record=True) as writer:
            args = ("native", "read", {"item": word.lower()})
            result = writer.request(*args, native=native)
            self.assertEqual(result, {"notes": [{"what": "first"}, {"what": "[redacted]"}]})
            self.assertEqual(writer.request(*args, native=native, sample=1), {"notes": []})
        request = self.send.call_args_list[0].args[0]
        body = json.loads(request.data)
        self.assertEqual(body["model"], tape.NATIVE)
        self.assertEqual(body["tools"], native)
        self.assertEqual(body["provider"]["max_price"], tape.CAPS[tape.NATIVE])
        self.assertNotIn(word.lower(), request.data.decode().lower())
        rows = (tape.ROOT / "native/archive.jsonl").read_text()
        self.assertNotIn(word.lower(), rows.lower())
        self.assertEqual(json.loads(rows.splitlines()[0])[1]["edits"], 2)
        self.assertEqual(tape.Tape().request(*args, native=native), result)

    def test_bad_path_and_missing_or_echoed_credentials(self):
        with tape.Tape(record=True) as writer:
            for stage in ("../escape", "/absolute", "foo/../x", "a//b", ""):
                with self.assertRaises(ValueError):
                    writer.request(stage, "", {})
            self.getenv.return_value = None
            with self.assertRaisesRegex(RuntimeError, "OPENROUTER_API_KEY"):
                writer.request("read", "", {})
            self.getenv.return_value = self.key
            with self.assertRaisesRegex(ValueError, "Credentials"):
                writer.request("read", "", {"text": self.key})
            self.send.assert_not_called()
            self.assertEqual(writer.spent, 0)
            self.send.side_effect = [response(json.dumps({"text": self.key})), OSError(self.key), response(cost=None)]
            for i in range(3):
                with self.assertRaises(RuntimeError) as err:
                    writer.request("read", "", {"i": i})
                self.assertNotIn(self.key, str(err.exception))
            self.assertEqual(self.send.call_count, 3)
            self.assertFalse(tape.ROOT.exists())
            pending = list((tape.BUILD / "pending").glob("*.json"))
            self.assertEqual(len(pending), 3)
            for path in pending:
                self.assertNotIn(self.key, path.read_text())
            self.assertGreater(writer.spent, 0)
        with tape.Tape(record=True, limit=writer.spent) as resumed:
            self.assertEqual(resumed.spent, writer.spent)
            with self.assertRaisesRegex(ValueError, "budget"):
                resumed.request("another", "", {})
            self.assertEqual(self.send.call_count, 3)

    def test_hard_cap_and_single_writer(self):
        with tape.Tape(record=True) as writer:
            with self.assertRaisesRegex(RuntimeError, "writer"):
                tape.Tape(record=True)
            script = """
import sys
from pathlib import Path
from public.pwd5 import tape
tape.BUILD, tape.ROOT = map(Path, sys.argv[1:])
try:
    tape.Tape(record=True)
except RuntimeError as err:
    if "writer is active" in str(err):
        sys.exit(0)
    raise
sys.exit("second writer opened")
"""
            subprocess.run([sys.executable, "-B", "-c", script, tape.BUILD, tape.ROOT], env={}, check=True)
            writer.request("one", "", {}, strong=True)
            self.assertEqual(json.loads(self.send.call_args.args[0].data)["model"], tape.READER_MODEL)
        with self.assertRaisesRegex(RuntimeError, "Inactive"):
            writer.request("another", "", {})
        with tape.Tape(record=True, limit=100) as resumed:
            self.assertEqual(resumed.spent, 0.0001)
            with self.assertRaisesRegex(ValueError, "budget"):
                resumed.request("two", "", {}, tokens=15_000_000)
        self.send.assert_called_once()

    def test_waiters_do_not_retry_an_uncertain_request(self):
        self.send.side_effect = TimeoutError
        with tape.Tape(record=True) as writer, ThreadPoolExecutor(4) as pool:
            jobs = [pool.submit(writer.request, "one", "", {}) for _ in range(4)]
            for job in jobs:
                with self.assertRaises(RuntimeError):
                    job.result()
            self.send.assert_called_once()
            self.assertEqual(len(list((tape.BUILD / "pending").glob("*.json"))), 1)

    def test_concurrent_calls_reserve_before_sending(self):
        started, release = Event(), Event()

        def wait(*args, **kwargs):
            started.set()
            self.assertTrue(release.wait(5))
            return response()

        self.send.side_effect = wait
        with tape.Tape(record=True, limit=0.002) as writer, ThreadPoolExecutor(4) as pool:
            jobs = [pool.submit(writer.request, "one", "", {}) for _ in range(3)]
            try:
                self.assertTrue(started.wait(5))
                self.assertGreater(writer.spent, 0.001)
                with self.assertRaisesRegex(ValueError, "budget"):
                    writer.request("two", "", {})
                with self.assertRaisesRegex(RuntimeError, "still running"):
                    writer.close()
            finally:
                release.set()
            self.assertTrue(all(j.result() == {"okay": True} for j in jobs))
            self.send.assert_called_once()
            self.assertEqual(writer.spent, 0.0001)
            writer.request("two", "", {})
            self.assertEqual(writer.spent, 0.0002)

    def test_parallel_append_and_replay(self):
        with tape.Tape(record=True) as writer, ThreadPoolExecutor(8) as pool:
            list(pool.map(lambda i: writer.request("batch", "read", {"row": i}), range(40)))
        offline = tape.Tape()
        self.assertEqual(offline.spent, 0.004)
        for i in range(40):
            self.assertEqual(offline.request("batch", "read", {"row": i}), {"okay": True})
        self.assertEqual(self.send.call_count, 40)
        self.assertFalse(list((tape.BUILD / "pending").glob("*.json")))
