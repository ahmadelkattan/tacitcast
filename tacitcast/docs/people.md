# Who can answer?

The [first message](messages-tour.md) is a request for a weekly dispatch draft. The order and stock systems supply most of the inputs. A rep can explain a missing order. A rep cannot settle a dispute about how a warehouse movement was booked.

Run `python build_messages.py` after installing the [runtime requirements](../requirements.txt). For a clean experiment use `--root` with a fresh directory. The combined command calls the company builder, reads the private inputs through the evaluator and writes `data/messages/inbox.jsonl` and `truth/messages.json`. It replaces only its own inbox file. An extra JSONL file in the same directory will also enter the public table.

## Replay boundary

Create one `People(root)` per chronological replay. The simulation harness owns this object. Give the asker the callbacks and public routing information only. Keep the evaluator, scenarios, private respondent state, drafts, labels and documentation out of the model's inputs. The module functions `people.answer` and `people.review` share a default instance rooted at the working directory. Start a new instance for a new run.

```python
from people import People

respondents = People()
question = {
    "kind": "context", "customer": "E08", "sku": "J01", "on": "2025-06-02",
    "text": "Can E08 take its usual orange press delivery on Monday?",
}
options = [
    {"label": "Shop will be shut", "fact_type": "closure"},
    {"label": "Quieter for a while", "fact_type": "temporary_drop"},
    {"label": "Not sure", "fact_type": "none"},
]
reply = respondents.answer("rep_se", question, options, "2025-05-27")
```

`at` is the knowledge cutoff. An ISO day means end of day UTC. A timestamp, including one with a UTC offset, gives an exact instant. `on` is the operating day being asked about and defaults to the UTC day of `at`. Supply it explicitly when following up on an earlier observation. Supply at least one of `customer` or `place` (a depot, line or material). Add `sku` to narrow the question. The text is for display. The simulation matches structured fields and never interprets the question with a model.

| Input | Meaning |
| --- | --- |
| `kind="context"` | Route by [stage and territory](../chain.yaml). Fenn covers North and West, Torin covers South and East. Riva knows the plant, Oren knows purchasing, Leni knows depots, Sela knows planning. |
| `kind="data"` | Ask `warehouse` or `finance` only. Other recipients get no interruption. Use `fact_type="none"` and classifications `transfer` and `sale` for the two alternatives. Leave classification off the unsure option. A transfer requires the origin depot in `place`, a SKU and a matching outbound sale to another depot on the specified day. Dated loads are visible at UTC day close. |
| Options | Each needs a label and a distinct pair of fact type and optional classification. Supported types are `temporary_drop`, `blocked_demand`, `borrowed_demand`, `closure`, `promotion`, `capacity_change`, `planned_decision`, `lasting_change` and `none`. |

The result is `None` or a dictionary with the selected `option`, `via` and sometimes a one-line `why`. Silence and an unsure tap both leave the question open.

* `via="person"` is answered evidence. A specific context answer includes a `stated` object with the person's `start`, inclusive `end`, `places`, `customers`, `products` and optional `quote` or `direction`. A lasting change can have a null end. For display changes, `why` says whether the shop added or removed space. A date can be wrong, the stated shops can cover only part of the disruption, and a quoted size can be an exaggeration. Preserve the wording of that claim. The object omits event IDs, realized effects and truth flags. Date the evidence when the person replies. A later question can elicit a revised account.
* `via="ai"` returns an earlier statement with `source` containing timestamp, speaker, thread and exact text. Count this as conversation evidence, even when the person was mistaken. Only a scoped human offer statement in that person's own AI chat can qualify. The AI-chat responder (the "proxy") uses the quoted shop and dates. It defers a place or SKU question, ambiguous evidence or an unsupported date to the person. A later report can disqualify an older quote. The simulator uses private revision timing for this veto and never adds new details to the quoted words. This is scripted recall.
* `respondents.revise(person, question, at, option=replacement, why=...)` records a correction to that person's answer for those coordinates and operating day. Omit the option to withdraw. The latest visible correction supersedes the earlier response, including proxy recall. In the consuming ledger, end-date the old assertion. A correction applies for the current replay.
* `respondents.remaining(person, at)` returns the number of human interruptions left in the ISO week. The hard limit is **two**, including skips. After two skips the same person, kind, place, customer and SKU stay muted for this replay even if the question is reworded or the date rolls forward. Exact earlier quotes and corrections do not use up one of the two interruptions (a "tap").

Two taps allow a question and a follow-up while limiting repeated interruptions. The skip rule prevents retries across week boundaries, at the cost of potentially muting a later, unrelated incident with the same coordinates. These are simulation choices. Willingness controls whether a person responds. Reliability controls whether they can give a specific answer. A miss, ambiguous match or missing option yields the unsure option if available, otherwise silence. Errors in the substance come from the person's beliefs. The fixture supplies structured scope on specific replies, which makes these simulated answers easier to use than real one-tap responses.

## Weekly review

Call `respondents.review(plan, at)` once on a fresh proposal at Sunday close. Supply records or a data frame with `depot`, `sku`, whole `cases` and ideally `date` (next Monday), `proposed` and `covered` (fact types already handled for the row). A directional change from an optional `baseline_cases` also counts as covered. Preserve the plan metadata to guard against reapplying a review.

The result has a Boolean `accepted` and an `edits` list. Each request carries depot, SKU, before, cases and why. Apply requests subject to central availability. The inbox contains the initial request and the reps' messages. Proposed numbers, handoffs and responses depend on the replayed plan, so they are generated at review time.

Sela can act on an offer or closure only once her own knowledge date has arrived and she has received the rep's WhatsApp. Each revision has its own date and delivery requirement. An earlier delivery cannot reveal a slipped reopening. The previous account stands until the update reaches her.

For each affected product Sela estimates the named shops' share of depot orders over 28 days, ending before the stated start and no later than the last completed day. She scales that share by the fraction of next week covered by the report. An offer adds half that share to proposed cases. A closure removes the share. For example, a shop with 10% of orders closing for three days trims a 700-case plan by 30 cases. This ties changes to the reported scope and prior business. The rule ignores actual uplift and any unverified size claim. It assumes equal weights for each day, enough history, and no competing offers and closures on the same row. No prior sales yield no edit.

Willingness is the chance of intervening. On a reliability miss Sela doubles the offer adjustment or halves the closure trim to leave stock for an early reopening. The rates and multipliers are illustrative. Acceptance means the proposal stands, including when she declines to change it. The historical dispatch records never change.

The first request arrives on Monday 30 December 2024 at 06:43 UTC, after the first Sunday cutoff. Either preauthorize the first proposal as part of the task or wait until the following issue to act on this request. Do not backdate the message. An evaluator ceiling that assumes every planner report arrived at its knowledge date can have more information than this callback.

## Recording and replay

Run these commands from the repository root with the runtime requirements installed. The default is seed 1731. Every seed in [the open list](../evaluator/development.py) replays offline.

```sh
python build_messages.py
python build_messages.py --seed 12001 --root build/example
python -m unittest tests.test_messages tests.test_people tests.test_tour
```

The public row contains only UTC timestamp, channel, speaker, thread and text. The evaluation harness can use `evaluator.read_trace(root)` for the private seed, report and trap annotations, current version, model, input fingerprint and gate counts. Never feed these fields to a model doing extraction. A mention labels an exchange, including an assistant reply that may carry little information. The label's snapshot is the human's full belief, so score only the scope actually stated. When the assistant draws a wrong inference, the label points to the assistant alone.

The calendar sets roles, topics, turns, recipients, times and a volunteering draw for each person and incident. An initial report and later revisions have separate wording batches. Someone who volunteers can repeat a claim through a second channel. These sources are correlated. Some routine conversations refer to real quantities in the previous day's simulated order tickets. Other errands are invented by the calendar. Routine chores are sampled with annual caps. Closed-shop substitutions and ticket selection use local random draws so a slip cannot reshuffle unrelated earlier weeks. Wording and judge batches can contain unrelated scenes from different days. This is an offline simulation, with no proof of prefix independence for arbitrary changes to future inputs.

### What gets through

1. DeepSeek V3.2 fills named speaker slots. The builder fixes the identity, order and clock. The writer sees briefs with required words and no private event ID, realized gain or undisclosed revision.
2. [Code](../message_gate.py) checks shape and speaker order, role labels, literal requirements, shops, known people, likely proper names, products, locations, figures, quantities, days, dates and period expressions. It flags vocabulary associated with unplanned decisions, offers, disruptions, staffing and effects. It tests stated windows, revision signals, speech acts, some impossible assistant actions and timing, and required unit conversions. The calendar and respondent use the same dated [belief snapshots](../beliefs.py).
3. GPT-4.1 mini checks the surviving drafts for cast, grounding, business claims, belief, intent and coherence against the same brief. It must return an explicit yes for each accepted exchange. A missing or malformed verdict fails. Structural matches cannot establish who meant what. A fluent invention can still pass both filters, particularly a lowercase name, relative date, novel product or an unsupported commitment expressed indirectly.
4. Send back the specific errors and applicable rubric. Four unsuccessful passes drop an ordinary scene. The request, traps, volunteered incidents and generated test rewrites have up to six additional individual attempts. Exhaustion stops the build. Controlled substitutions have separate bounded retries that preserve the intervention. A failed set never becomes a smaller set by quietly skipping the case. Checks run on every replay, using the recorded verdict keyed to that exact judge request. No editorial overrides exist.

`llm.chat(messages, **settings)` defaults to replay. SHA-256 of the canonical JSON request body covers model, messages and decoding settings. A loose response or a line in the local `archive.jsonl` supplies the text, model and provider usage. Drafts include rejected text and are unsuitable as evidence. Record mode fills misses. Live mode bypasses the cache. Other clients can set `LLM_MODE`, `LLM_MODEL`, `LLM_BASE_URL` and `LLM_API_KEY`. The endpoint is outside the request hash. Keep separate caches for different providers. OpenRouter also accepts `OPENROUTER_API_KEY` from the process environment. New calls can give different words.

### Frozen runs

The [evaluation plan](evaluation-plan.md) pins the SHA-256 of the message builder, calendar, beliefs, people, recording client, checks, prompts, model IDs and trace reader. Pin the company and environment separately. For a new open seed add `--mode record --workers 8` to the build command. Only the offline harness should make these calls.

The annual panel was retired unopened, so no sealed run will happen and this section only documents the mechanism. For a sealed run, use a fresh, private output directory per seed. Have the harness pass the preregistered hash, seed and folder. Keep the provider credential in the environment. This example refers to variables populated by that harness.

```sh
python build_messages.py --sealed "$FROZEN_HASH" --seed "$SEED" --root "$PRIVATE_RUN" --mode record --workers 8
python build_messages.py --sealed "$FROZEN_HASH" --seed "$SEED" --root "$PRIVATE_RUN"
```

The command verifies the version before building, isolates responses under `truth/recordings` there and prints only a count on success. A cache miss stops replay. Keep the inbox, drafts and private labels inaccessible until evaluation. The provider processes the prompts. Local import checks and a hash cannot enforce secrecy against a caller with disk access. Use an isolated worker with time-limited public inputs, persistent respondent state, evaluator-owned budgets and proposal metadata. Avoid debugging with message text on sealed runs.

## Evaluation sets

Use [the readers](../evaluator/message_sets.py) from a separate scoring process. Keep labels, model identity, seed, variant, pairing and filenames out of the extractor. Evaluate one world at a time with fresh state. Do not tune on the alternate writer or these pairs. The offline checks can be reproduced after building each open year under a directory named by its seed.

```sh
python -m evaluator.held_writer
python -m evaluator.counterfactual build/dev
python -m evaluator.message_audit build/dev
```

* `read_held_out(seed)` returns `messages` and private `labels` for 1731 and 12001. Gemini 2.5 Flash Lite words the same calendar under the same checks. Compare full-year errors and matched turns separately, including the negative examples that disappear because of different rejection rates. This measures sensitivity to writing style. The dates, actors and event mechanism are shared.
* `read_pairs()["pairs"]` contains independent `base` and `variant` message lists, their `expected_base` and `expected_variant` active facts and variant `status`. Score both arms and the precise changed fields. A tentative idea and a withdrawal both leave no active fact, with different histories. A subsequent correction replaces only the named store. Dates include the last day. An empty product list denotes the whole shop. Compare the estimate case-insensitively and verify quotations against the actual source text. Preserve the words rather than converting “triple” into a trusted multiplier.
* The other changes are a new end date, direct shop substitution, rephrasing, shorthand, a transposition outside protected values, sentence reordering and two irrelevant follow-ups. For reordering, both sides include the same added paperwork question. A mention of a different shop on a receipt, or uncertainty about printing a copy, must leave the plan intact. The shorthand task requests compressed language and does not guarantee fewer characters.
* Report per kind, then group uncertainty by source report and seed. Reports and revisions are correlated. Count false positives on routine messages and outcomes on traps as well. Include the [simple regex baseline](../evaluator/message_audit.py), a metadata-only baseline and a budget-matched sweep of region questions. A second channel or high acceptance rate provides no independent validation.

### What simple rules can solve

The 17 development builds contain **28,972 turns**. The code and judge checks described above (the "gate") checked 22,071 draft exchanges. Code rejected 8,543 (38.71%). The judge rejected 946 of the remaining 13,528 (6.99%). Of 13,265 optional scenes, 1,107 (8.35%) ran out of retries. All 424 required scenes passed. The two alternate years have 3,220 turns and drop 246 of 1,569 optional scenes (15.68%). Across those alternate years 3,043 turns share speaker, thread and time with a primary turn, including all 32 event-linked turns. Matching these coordinates outside the evaluator would leak the pairing.

A few regular expressions initially recovered every active target in 333 pairs. The suite now contains **407 pairs**, eleven variations of each of 37 rep reports from 15 development seeds. It includes revisions, 25 reports of closures and 12 of promotions. The old rule takes the last store code, extreme written dates, listed juice codes and any “triple” cue. It checks modal words in the opening and interprets a follow-up without a shop code as withdrawal. It gets **314/407** pairs exactly right on both active facts. This baseline does not predict provenance or distinguish tentative from withdrawn status.

| Intervention | Both arms correct, out of 37 |
| --- | ---: |
| End date, shop substitution, correction, paraphrase, shorthand, typo, sentence order | 37 each |
| Tentative plan | 36 |
| Withdrawal | 19 |
| Other shop's paperwork, tentative admin aside | 0 each |

Even a rule selecting rep WhatsApps with two day–month strings finds all 37 planner reports, along with 66 unrelated messages. The alternate years give 6 hits and 8 extras. These are development diagnostics after responding to criticism, with no claim that the revised cases defeat a better rule.

## Limits of this evidence

The simulator knows the stage and type and mostly varies timing, scope and estimated size. The fabricated promotion is always a fixed claim about S05. Structured answers to broad region queries can expose a whole belief with one tap. A private revision can invalidate an old AI quote at midnight, before the next visible note. Recreating the respondent resets budgets and adding redundant scope can change the skip key. The harness must enforce chronology and canonical questions.

The review rule scales proposed net dispatch after inventory and rationing. A real planner could adjust gross shop demand and reallocate stock instead. The caller controls which types count as already covered. Neither the edits nor the simulated acceptance rate establish real planner approval.

The same generator supplies scenarios and labels. The same judge filters both writers. Wording often reuses the brief's vocabulary, short acknowledgments and familiar requests. Many changes arrive as one-way messages without confirmation. The variants concentrate on two retail report types and two routes, with explicit dates, repeated amendment patterns and protected codes. A model can exploit these cues, even without private labels. A public checkout allows lookup. A stronger claim about understanding needs independent conversations, varied relative dates, ambiguous entities, different business settings and blinded human evaluation.
