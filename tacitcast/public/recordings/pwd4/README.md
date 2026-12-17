# PWD4 recordings

Model responses and receipts recorded by the PWD4 session (December 2026), plus
new TimesFM path arrays and MiniLM pair logits. Earlier folders are read only:
a PWD4 run looks a request up in `../loop` and `../pwd3` first and records a
miss here. The request SHA-256 names the inputs, including prompts and
settings. It does not authenticate a response. Repository history pins the
responses.

| Folder | What | Model |
|---|---|---|
| `fill` | The stand-in assistant's tool calls: one reply for each text it was shown, and one for each answer it passed on | DeepSeek V4 Flash (the default), DeepSeek V4 Pro, Qwen 3.8 Flash |
| `reply` | The stand-in person's answers to the record's questions | DeepSeek V4 Pro (careful), DeepSeek V4 Flash (careless) |
| `card`, `chain` | PWD3's reader on true raw texts only (the first fair ceiling of round 0), and PWD3's listener and reader refitted on unlocked tasks | DeepSeek V4 Flash, DeepSeek V4 Pro |
| `paths` | TimesFM 2.5 paths for histories no earlier tape holds | local |
| `ranks.jsonl` | MiniLM pair logits no earlier tape holds | local |
| `stockout.npz` | TimesFM 2.5 sample paths (100 paths, 7 days) for the retail second tests, keyed by a hash of the history. No retail series is stored | local |

Each stage folder holds one `archive.jsonl`: a line for each response, as the
request SHA-256 and the returned text, model name, token counts and cost from
OpenRouter. No prompt, header or credential is stored. `SHA256SUMS` lists every
file here, and [`archive.py`](../../pwd4/archive.py) checks it and the
[cost file](../../pwd4/results/costs.json) against the receipts. The provider
that served each call behind OpenRouter was not recorded.

Two things a reader should know:

* **One word was removed from two responses.** A scan before the commit found
  a word this repository excludes in the free-text `reply` field of two `fill`
  responses, echoed from a made-up place name in a benchmark text. It was
  replaced by `[one word removed]`. The loop does not read that field, both
  responses hold no note, and every result was rerun offline and is unchanged.
* **Some answers were paid for twice and kept once.** The locked run recorded
  five lanes at once. Where two lanes put the same question to the stand-in
  person at the same moment, both calls were paid and the later response
  replaced the earlier under the same request SHA-256. The published results
  are those of the offline rerun from the responses kept here. The cost file
  counts kept responses only: at most $0.40 more was paid for replaced ones.

The texts derive from [Dr-CiK](https://huggingface.co/datasets/ServiceNow/Dr-CiK),
© 2026 ServiceNow, Inc., under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The retail second tests forecast series from
[FreshRetailNet-50K](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K),
Dingdong-Inc, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
([adapter and limits](../../../docs/public-data.md#real-retail-and-stockouts)).
The company's chat comes from this repository's own generator.
See [full attribution, modifications and limits](../../benchmarks.md#attribution-and-contamination).
No endorsement is implied. No credential is stored in any recording.
