"""All provider traffic here is simulated, even in live mode."""

import io
import json
import os
import tempfile
import unittest
from http.client import IncompleteRead
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

import llm


def response(text="All set"):
    result = {
        "choices": [{"message": {"content": text}}],
        "usage": {"cost": 0.0007, "prompt_tokens": 40, "completion_tokens": 2},
        "extra": "never saved",
    }
    return io.BytesIO(json.dumps(result).encode())


class ChatTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {}, clear=True))
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory())) / "recordings"
        self.messages = [{"role": "user", "content": "Is the order ready?"}]
        self.send = self.enterContext(patch("llm.urlopen", side_effect=AssertionError("network")))

    def test_record_once_and_replay_offline_without_credentials(self):
        key = "test credential"
        with patch.dict(os.environ, OPENROUTER_API_KEY=key, LLM_MODE="record"):
            self.send.side_effect = [response()]
            for _ in range(2):
                text = llm.chat(self.messages, temperature=0.4, seed=3, recordings=self.folder)
                self.assertEqual(text, "All set")
            self.send.assert_called_once()
            request = self.send.call_args.args[0]
            self.assertEqual(request.full_url, llm.OPENROUTER + "/chat/completions")
            self.assertEqual(request.get_header("Authorization"), f"Bearer {key}")
            self.assertEqual(json.loads(request.data)["messages"], self.messages)

        (path,) = self.folder.iterdir()
        self.assertEqual(
            json.loads(path.read_text()),
            {
                "text": "All set",
                "model": llm.DEFAULT_MODEL,
                "cost": 0.0007,
                "prompt_tokens": 40,
                "completion_tokens": 2,
            },
        )
        self.send.reset_mock()
        self.send.side_effect = AssertionError("network")
        with patch("socket.socket", side_effect=AssertionError("network")):
            reordered = [{"content": self.messages[0]["content"], "role": "user"}]
            replay = llm.chat(reordered, seed=3, temperature=0.4, recordings=self.folder)
            self.assertEqual(replay, "All set")
            for changed in ({"seed": 4}, {"model": "other"}, {"messages": []}):
                args = {"messages": self.messages, "seed": 3, "temperature": 0.4} | changed
                with self.assertRaisesRegex(FileNotFoundError, r"recordings/[0-9a-f]{64}\.json"):
                    llm.chat(**args, recordings=self.folder)
        self.send.assert_not_called()

    def test_live_uses_configured_endpoint_and_skips_cache(self):
        os.environ.update(
            LLM_BASE_URL="https://example.test/v1/",
            LLM_MODEL="writer",
            LLM_API_KEY="test credential",
        )
        self.send.side_effect = [response("A"), response("B")]
        for mode, expected in [("record", "A"), ("live", "B"), ("replay", "A")]:
            self.assertEqual(llm.chat(self.messages, mode=mode, recordings=self.folder), expected)
        self.assertEqual(self.send.call_count, 2)
        request = self.send.call_args.args[0]
        self.assertEqual(request.full_url, "https://example.test/v1/chat/completions")
        self.assertEqual(json.loads(request.data)["model"], "writer")

    def test_no_credential_forwarding_or_error_leaks(self):
        key = "private test credential"
        os.environ.update(OPENROUTER_API_KEY=key)
        with self.assertRaisesRegex(RuntimeError, "LLM_API_KEY"):
            llm.chat(self.messages, base_url="https://example.test", mode="live")
        self.send.assert_not_called()
        with self.assertRaisesRegex(ValueError, "credentials"):
            llm.chat(self.messages, mode="live", extra=key)
        failures = [HTTPError("url", 401, key, {}, None), response(key), IncompleteRead(b"")]
        self.send.side_effect = failures
        for _ in failures:
            with self.assertRaises(RuntimeError) as caught:
                llm.chat(self.messages, mode="record", recordings=self.folder)
            self.assertNotIn(key, str(caught.exception))
        self.assertFalse(self.folder.exists())
