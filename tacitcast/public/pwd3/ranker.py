"""Frozen MS MARCO MiniLM pair logits. Offline replay needs only the JSONL tape.

The Apache-2.0 cross-encoder is optional. To record new pairs, first run
`python -m public.pwd3.ranker --download` and use the public model environment.
"""

import argparse
import json
import math
import re
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock

REPO = "cross-encoder/ms-marco-MiniLM-L6-v2"
REVISION = "233902d25c440f23af6f7d6e94d2946bac0bee0a"
LIMIT = 512
FOLDER = Path("build/models/minilm")
TAPE = Path(__file__).parents[1] / "recordings" / "pwd3" / "ranks.jsonl"
FILES = {
    "config.json": "380e02c93f431831be65d99a4e7e5f67c133985bf2e77d9d4eba46847190bacc",
    "model.safetensors": "821d1aa69520101d6e0737f78a042ae25b19e5cb9160701909d10434f4aeb0ae",
    "special_tokens_map.json": "3c3507f36dff57bce437223db3b3081d1e2b52ec3e56ee55438193ecb2c94dd6",
    "tokenizer.json": "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66",
    "tokenizer_config.json": "a5c2e5a7b1a29a0702cd28c08a399b5ecc110c263009d17f7e3b415f25905fd8",
    "vocab.txt": "07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3",
}


def checkpoint(download=False):
    from public.pretrained import _checkpoint

    return _checkpoint(FOLDER, REPO, REVISION, FILES, download)


def _load():
    folder = checkpoint()
    import torch
    from transformers import BertForSequenceClassification, BertTokenizerFast

    torch.set_num_threads(1)
    tokenizer = BertTokenizerFast.from_pretrained(folder, local_files_only=True)
    model = (
        BertForSequenceClassification.from_pretrained(
            folder, local_files_only=True, use_safetensors=True
        )
        .cpu()
        .eval()
    )

    @torch.inference_mode()
    def score(query, text):
        inputs = tokenizer(
            query,
            text,
            truncation="longest_first",
            max_length=LIMIT,
            return_tensors="pt",
        )
        return model(**inputs).logits.item()

    return score


def key(query, text):
    request = [REPO, REVISION, "longest_first", LIMIT, query, text]
    return sha256(
        json.dumps(request, ensure_ascii=False, separators=(",", ":")).encode()
    ).hexdigest()


class Ranker:
    """One writer per tape. Threads share the same model, cache and flush lock."""

    def __init__(self, record=False, *, path=TAPE):
        self.record = record
        self.path = Path(path)
        self._lock = Lock()
        self._score = None
        self._values = {}
        if self.path.is_file():
            last = ""
            with self.path.open(encoding="utf-8") as lines:
                for line in lines:
                    k, value = json.loads(line)
                    if (
                        not re.fullmatch("[0-9a-f]{64}", k)
                        or k <= last
                        or type(value) is not float
                        or not math.isfinite(value)
                        or value != round(value, 6)
                    ):
                        raise ValueError(
                            f"Invalid or out-of-order logit in {self.path}"
                        )
                    self._values[k] = value
                    last = k

    def __call__(self, query: str, text: str) -> float:
        k = key(query, text)
        with self._lock:
            if k not in self._values:
                if not self.record:
                    raise FileNotFoundError(f"Missing MiniLM recording {k}")
                if self._score is None:
                    self._score = _load()
                value = round(float(self._score(query, text)), 6)
                if not math.isfinite(value):
                    raise ValueError("Nonfinite MiniLM logit")
                self._values[k] = value
            return self._values[k]

    def flush(self):
        if not self.record:
            return
        with self._lock:
            root = self.path.parent
            root.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile("w", dir=root, delete=False) as out:
                temp = Path(out.name)
                try:
                    for item in sorted(self._values.items()):
                        out.write(json.dumps(item, separators=(",", ":")) + "\n")
                    out.flush()
                    temp.replace(self.path)
                finally:
                    temp.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--download", action="store_true", help="Fetch any missing files"
    )
    print(checkpoint(download=parser.parse_args().download))
