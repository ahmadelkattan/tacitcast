"""Small chat-completions client. Default replay never looks up a key or opens a socket."""

import json
import os
from functools import lru_cache
from hashlib import sha256
from http.client import HTTPException
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError
from urllib.request import Request, urlopen

OPENROUTER = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "deepseek/deepseek-v3.2"


def _encode(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode()


def _complete(endpoint, body):
    # Never send an OpenRouter credential to a custom provider.
    key = os.getenv("LLM_API_KEY")
    if endpoint == OPENROUTER:
        key = key or os.getenv("OPENROUTER_API_KEY")
    if not key:
        raise RuntimeError("Set LLM_API_KEY (or OPENROUTER_API_KEY for OpenRouter)")
    if _encode(key)[1:-1] in body:
        raise ValueError("Refusing to include credentials in a prompt or settings")

    try:
        request = Request(endpoint + "/chat/completions", data=body)
        request.add_header("Content-Type", "application/json")
        request.add_unredirected_header("Authorization", f"Bearer {key}")
        with urlopen(request, timeout=240) as response:
            result = json.load(response)
        text = result["choices"][0]["message"]["content"]
        usage = result.get("usage") or {}
        if not isinstance(text, str) or not text.strip() or not isinstance(usage, dict):
            raise ValueError
    except HTTPError as exc:
        raise RuntimeError(f"Chat provider returned HTTP {exc.code}") from None
    except (HTTPException, OSError, ValueError, TypeError, KeyError, IndexError):
        # Provider errors can echo headers, URLs or the entire request.
        raise RuntimeError("Chat request failed or returned no usable text") from None

    if key in text:
        raise RuntimeError("Refusing a response containing credentials")
    record = {"text": text}
    for name in ("cost", "prompt_tokens", "completion_tokens"):
        number = usage.get(name)
        record[name] = number if type(number) in (float, int) else None
    return record


@lru_cache(maxsize=8)
def _archive(path, modified):
    # Frozen recordings use the same request keys as loose files. Only read an
    # archive inside the caller-selected cache, never a sibling evaluation set.
    with path.open(encoding="utf-8") as file:
        return dict(json.loads(line) for line in file)


def _cached(path):
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    archive = path.with_name("archive.jsonl")
    if archive.is_file():
        return _archive(archive, archive.stat().st_mtime_ns).get(path.stem)
    return None


def chat(
    messages,
    *,
    model=None,
    mode=None,
    base_url=None,
    recordings=Path("recordings"),
    **settings,
) -> str:
    """Return one assistant turn. Record fills cache misses, live bypasses the cache.

    LLM_MODE, LLM_MODEL and LLM_BASE_URL supply defaults. Pass provider settings
    such as temperature as keyword arguments. Only the JSON request body determines
    the filename, so a replay needs neither the endpoint nor credentials.
    """
    mode = mode or os.getenv("LLM_MODE", "replay")
    if mode not in ("replay", "record", "live"):
        raise ValueError("Expected replay, record or live")
    model = model or os.getenv("LLM_MODEL", DEFAULT_MODEL)
    body = _encode(dict(model=model, messages=messages, **settings))
    path = Path(recordings) / f"{sha256(body).hexdigest()}.json"
    if mode != "live":
        saved = _cached(path)
        if saved is not None:
            if saved.get("model", model) != model:
                raise ValueError("Recording model does not match request")
            return saved["text"]
        if mode == "replay":
            raise FileNotFoundError(
                f"Missing recording {path}. Use record mode to create it."
            )

    endpoint = (base_url or os.getenv("LLM_BASE_URL", OPENROUTER)).rstrip("/")
    record = _complete(endpoint, body)
    if mode == "record":
        path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
            temp.write(_encode(dict(model=model, **record)) + b"\n")
        Path(temp.name).replace(path)
    return record["text"]
