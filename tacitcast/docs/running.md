# Run and verify

[Overview](../../README.md) · [Results](findings.md) · [Study archive](archive.md) · [Limitations](limitations.md) · [Licences and attribution](attribution.md)

This guide goes from the quickest check to the heaviest: the five-minute purchase replay, the read-only record server, the fixture tests, full regeneration of the simulated company and the historical benchmark replays.

Run the commands from the `tacitcast` folder of a clone. The demo also runs from the root. The purchase demonstration, the record server and the fixture tests need no credentials, model weights, raw benchmark archive or generated company.

## Five-minute replay: follow one order

With [uv](https://docs.astral.sh/uv/guides/scripts/), run the [demo](../demo.py). The first invocation can download Python and the two pinned libraries, NumPy and PyYAML. Once they are cached, add `--offline` after `uv run` to block any further download.

```sh
uv run --python 3.13 demo.py
```

This replays the [recordings](../company/recordings/pw4/) through the decision worker, the separate process that makes each purchase decision, and [checks](../evaluator/pw4/export.py) the summary, the digest of the full decision table and the six branch traces against the committed results. It then prints the on-time branch, in which the rep's yes is true and arrives in time. Look for these lines.

```text
Primary, 96 decisions | ordinary -49.20 (96 calls) | loop -72.50 (38 calls)
…
S01-J01-20251106/allocation/rep_se
…
11-03 16:00  Release 140 cases.
…
11-06 16:00  Demand 140. Net vs records +7.55.
```

The first line gives totals for the primary setting, in which the rep answers from what he has heard and may withhold a correction: `ordinary` is the buyer who always asks, and `loop` is TacitCast. The second line names the gap: customer S01, product J01, the order for 6 November, the missing allocation and its owner, the South rep. Positive means lower cost than records alone, a buyer who never calls, in units of one case's sale price. Append `--branch stale` to see the same reply cost 22.45 when the order fell through. Other choices are `corrected`, `late`, `wrong` and `silent`. [Inspect the six branches](../evaluator/pw4/results/trace/) or [read the arithmetic](loop-demo.md).

## Read the record

Run `python3 -m company.pw4.record` to start a local [Model Context Protocol (MCP) resources server](../company/pw4/record.py), through which an AI assistant can read two fixed snapshots of the loop's record. It uses only the Python standard library and waits silently for JSON on standard input. Send one message per line. Close the input (Ctrl-D in a POSIX shell) to exit. If uv manages your only Python installation, use `uv run --offline --python 3.13 -m company.pw4.record` after the demo.

For a complete exchange in a POSIX shell, run this block.

```sh
python3 -m company.pw4.record <<'JSON'
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"local","version":"1"}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","id":2,"method":"resources/list"}
{"jsonrpc":"2.0","id":3,"method":"resources/read","params":{"uri":"record://south/2025-11-03/confirmation"}}
JSON
```

Expect three replies. The first names `south-record`. The second lists `confirmation` and `replacement`. The last returns the [confirmation](../company/recordings/pw4/snapshots/confirmation.json) as JSON text, including “All 40 extra J01 cases are firm and ours alone.” Replace the URI's last word with `replacement` to see the [correction](../company/recordings/pw4/snapshots/replacement.json). These are alternative snapshots at Monday close. The server offers no write tool or network endpoint.

## Fixture tests and preflight

For a reusable environment without uv, install the [base requirements](../requirements.txt) once. Run the following in a POSIX shell.

```sh
python3.13 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python preflight.py
python demo.py
python -m unittest -v tests.fixtures
```

The [fixture list](../tests/fixtures.py) covers the order, prices, record, field readers and replay checks. Expect `Preflight passed.` and a test result of `OK`. [CI](../../.github/workflows/fixtures.yml) runs these, the figure checks and the page tests [without network access](https://docs.docker.com/engine/network/drivers/none/).

[Preflight](../preflight.py) reports the Python version, platform, free disk space, input sizes and a rough estimate of runtime. It checks package pins and verifies the digests of the inputs that are present. Pass the profile you need as an argument, as in the table below. A failed check exits nonzero. No profile downloads inputs, decodes benchmark tasks or starts models.

| Command | What it checks |
| --- | --- |
| `python preflight.py` | Demo packages, recordings, snapshots, settings and traces |
| `python preflight.py company` | Development packages, settings and inbox recordings |
| `python preflight.py public` | Base packages, pinned Dr-CiK archive and recording manifests for the historical chain |
| `python preflight.py gift` or `python preflight.py retail` | Public packages and the respective Parquet files |
| `build/models/env/bin/python preflight.py models` | Separate model environment and the four comparison checkpoints |

For exact company and historical forecast checks use x86-64 Python 3.13. The [model comparisons](public-data.md#local-models-and-licences) used a separate arm64 Python 3.12 environment. [Small floating-point changes](../public/pwd3/README.md#offline-check) can break byte comparisons. A successful preflight cannot guarantee identical arithmetic.

## Figures and the demonstration page

The figures and both web pages are drawn from saved results and the [component map](architecture.md#the-diagram-element-by-element). Each check below redraws in memory and compares with the files, without writing. For the PNG previews it compares the size and a digest of the source drawing, not the pixels.

```sh
python plot_loop.py --check
python plot_recovery.py --check
python plot_comparisons.py --check
python plot_asking.py --check
python plot_preview.py --check
python build_site.py --check
```

Run a script without `--check` to redraw. The same checks cover the narrow drawings for phones. Writing the [repository preview](preview-1280x640.png), [link preview](../site/preview-1200x627.png) and [portrait post image](overview-1200x1500.png) needs Node with Playwright. [The page tests](../tests/test_site.py) compare the pages with a fresh build, check every message against the recorded traces and make sure nothing loads from outside the folder.

Open [the demonstration](../site/index.html) or [the findings page](../site/findings.html) from a local copy. Neither page needs a server. With Node, Playwright, Chromium and WebKit installed, run `node tests/site_playback.js` for the optional browser checks. [A workflow](../../.github/workflows/pages.yml) publishes the `site` folder to GitHub Pages from `main` once the repository is public.

## Replays and full company regeneration

**Export the purchase decisions** with `python -m evaluator.pw4 --out build/pw4/result`. This [replay](../evaluator/pw4/__main__.py) also writes the full decision table as `decisions.jsonl`. Prices in the files use hundredths of the sale price.

**Rebuild the fictional company** in a clean checkout. Use the activated base environment above. The first line below installs the extra [development packages](../requirements-dev.txt). The remaining commands run offline.

```sh
python -m pip install -r requirements-dev.txt
python preflight.py company
python build_messages.py
python trust.py
python replay.py
```

[The combined build](../build_messages.py) regenerates exports under `data/` and answers under `truth/` with the recorded wording. To generate only the operational company and answers, use `python build.py` instead. [The rolling replay](../replay.py) needs these exports. After a build, `python plot_tour.py` redraws the [tour charts](charts/) and `python make_samples.py` the [samples](../samples/); neither has a check of its own.

**Recheck the annual exhibits** separately. These [earlier](../evaluator/headroom.py) and [later](../evaluator/value.py) development replays rebuild their own simulations and compare the tables. Allow tens of minutes.

```sh
python -m evaluator.headroom
python -m evaluator.value
```

## Historical forecast replays

**Read the [study archive](archive.md) first.** Some historical commands score the labelled Dr-CiK tasks, read the 80 tasks whose outcomes are withheld, or rebuild local draft forecasts and tracked files. Use a disposable checkout for those studies. The fixture suite does none of these things. Each study guide lists the exact inputs it needs. A replay reuses saved model replies, while a fresh collection can cost money and produce different text, so keep the recording and live modes off.

* **Archive setup only.** `python -c 'from public.data import download; download()'` downloads the [pinned archive](../public/data.py) to `build/Dr-CiK_public.tar.gz` if missing. Check it with `python preflight.py public`. The [PWD6 guide](../public/pwd6/README.md#reproduce-from-the-repository-root) has its own development replay independent of the earlier chain.
* **Locked PWD4 forecast arrays only.** After the [original preparation steps through `final prepare`](../public/pwd4/README.md#offline-check), use `python replay_locked.py` in place of `python -m public.pwd4.final run`. The preparation steps include broader evaluations and draft generation. With the detached inputs, pooled corpus, fit and recordings already present, [the new entry point](../replay_locked.py) runs forecast workers in scratch space, without invoking the scorer. It checks [published folder digests](../public/pwd4/results/final/arrays.json) first, then any local arrays, before copying verified outputs to `build/pwd4/final/`. Empty output folders are valid. A conflicting local array stops the copy. Back up any earlier output before you move it out of the way. To check existing outputs alone, use `python -m public.pwd4.arrays --check`.
* **GIFT-Eval-CTX or FreshRetailNet.** Install `python -m pip install -r requirements-public.txt`. The [public guide](public-data.md#local-models-and-licences) separates the download switches, replay commands and local models. The [archive](archive.md#other-public-data) lists the commands with files already present.
* **Model regeneration.** Follow the [separate model setup](public-data.md#local-models-and-licences) only for local predictions or model tests. Its design commands also require the benchmark and calculate scores. Read [licences and restrictions](attribution.md) before obtaining weights.

**Full discovery**, a run of every test, switches on further tests when the data, builds and model weights they need are present, and skips the rest. Use it in a checkout with the development and public requirements. The model executable is needed when the optional checkpoints are present.

```sh
PUBLIC_MODEL_PYTHON=build/models/env/bin/python CUDA_VISIBLE_DEVICES='' \
  HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 \
  .venv/bin/python -m unittest discover -s tests -v
```
