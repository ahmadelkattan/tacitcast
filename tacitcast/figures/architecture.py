"""Components of the research figure. A label, its actor and its source travel together."""

from typing import NamedTuple


class Part(NamedTuple):
    title: str
    detail: str
    shape: str
    actor: str
    study: str
    role: str
    refs: tuple


D = "Dr-CiK"
G = "GIFT-Eval-CTX"
P = "Purchase"
C = "Simulated company"
BOTH = f"{D}, {P}"

PARTS = {
    "task": Part(
        "Work request", "Series and horizon", "page", "", D,
        "Project the task onto the history, subject and dates to predict. Keep future values out.",
        (("public/acquisition/inputs.py", "project"), ("loop/types.py", "Series")),
    ),
    "model": Part(
        "Forecast model", "TimesFM 2.5", "model", "forecast", D,
        "Run TimesFM 2.5 on history. Interpolate its quantiles at each forecast step. "
        "Some studies replay saved predictions.",
        (("public/pretrained.py", "_Predictor.__call__"), ("public/pretrained.py", "paths"),
         ("public/pwd6/inputs.py", "numbers")),
    ),
    "executor": Part(
        "Effect executor", "Adjust affected dates", "code", "code", f"{D}, {G}",
        "Repair past inputs before forecasting again. Apply forward effects only to the dates and paths "
        "they cover. The supplied stack and earlier listener use the shared executor. "
        "The later records implement their own event arithmetic.",
        (("effects.py", "adjust"), ("public/forecast.py", "forecast_effects"),
         ("public/pwd3/record.py", "forecast"), ("loop/ledger.py", "Ledger.forecast"),
         ("loop/pwd5/__init__.py", "Ledger.mend"), ("loop/pwd5/__init__.py", "Ledger.forecast"),
         ("loop/pwd6/__init__.py", "StudyRecord.forecast")),
    ),
    "paths": Part(
        "Forecast", "Paths or point values", "stack", "", f"{D}, {G}",
        "Return a forecast distribution on Dr-CiK or an adjusted point forecast on GIFT-Eval-CTX.",
        (("public/forecast.py", "forecast_effects"), ("public/gift.py", "correct")),
    ),
    "score": Part(
        "Score forecasts", "sCRPS or relative MASE", "end", "code", f"{D}, {G}",
        "The evaluator scores scaled CRPS or relative MASE. These outcomes never drive an earlier search.",
        (("public/metrics.py", "score"), ("public/gift.py", "mase"), ("public/gift.py", "aggregate")),
    ),
    "backtest": Part(
        "Score past forecasts", "Completed windows", "code", "code", D,
        "Rerun the model from rolling origins on completed history and score each window against what "
        "was observed. Only data available at issue is used.",
        (("loop/detect.py", "origins"), ("loop/detect.py", "backtests"), ("loop/detect.py", "crps")),
    ),
    "miss": Part(
        "Review misses", "Which need context?", "code", "both", D,
        "A language model judges, from completed history alone, which missed windows need a person to "
        "explain a distortion, event or fault. Code weighs that judgement with seasonal, weekday, quality "
        "and peer checks. An earlier study fitted detection, routing and trust weights offline on "
        "development blocks.",
        (("loop/detect.py", "diagnose"), ("loop/detect.py", "probability"),
         ("public/acquisition/fit.py", "detectors"), ("public/acquisition/fit.py", "fit"),
         ("loop/policy.py", "execute")),
    ),
    "need": Part(
        "Need card", "Dates and search terms", "page", "", D,
        "Request upcoming changes and flag qualifying past misses. A later card also points to recent jumps.",
        (("loop/detect.py", "cards"), ("loop/pwd5/needs.py", "misses"), ("loop/form.py", "card")),
    ),
    "supplied": Part(
        "Given documents", "Dr-CiK evidence", "stack", "", D,
        "An alternative input. Hand the reader the supporting documents directly.",
        (("public/baselines/study.py", "predict_row"),),
    ),
    "extract": Part(
        "Prepare effects", "Check quotes", "code", "both", D,
        "A model proposes effects and code checks the cited evidence.",
        (("public/baselines/extract.py", "extract"), ("effects.py", "check"),
         ("public/forecast.py", "_prepare")),
    ),
    "gift": Part(
        "GIFT-Eval-CTX", "Released Chronos-2 forecasts + supplied effects", "stack", "", G,
        "The full comparison uses released Chronos-2 point forecasts. Code translates numerical "
        "annotations computed from outcomes. No document reader or search is involved.",
        (("public/gift.py", "evaluate"), ("public/gift.py", "translate"), ("public/gift.py", "correct")),
    ),
    "search": Part(
        "Search documents", "Shared or routed text", "code", "code", D,
        "PWD3 searches a shared collection. Missing fields or conflicting claims steer another pass. "
        "Asking variants route the query to a simulated document holder. A returned text enters the same reader.",
        (("public/pwd3/policy.py", "missing"), ("public/pwd3/policy.py", "choose"),
         ("public/pwd3/policy.py", "listen"), ("loop/search.py", "Index.search"),
         ("public/pwd3/people.py", "Directory.answer")),
    ),
    "read": Part(
        "Read evidence", "Test past repairs", "code", "both", D,
        "A language model reads candidate texts. MiniLM scores query and text pairs. Check the quotes "
        "and replay proposed repairs on completed history to retain, replace or reject them.",
        (("public/pwd3/evidence.py", "get_card"), ("public/pwd3/evidence.py", "check_card"),
         ("public/pwd3/ranker.py", "Ranker"), ("public/pwd3/evidence.py", "validate"),
         ("loop/close.py", "replay"), ("public/pwd3/record.py", "update"),
         ("public/pwd3/record.py", "stop_at")),
    ),
    "record": Part(
        "Claim record", "Sources, dates, versions|Agreement and rivals", "record", "", BOTH,
        "Keep quotes, provenance, issue and receipt times, and superseded versions. The strict record "
        "groups shared origins and tests support field by field. Authority is supplied. The earlier "
        "listener has its own fact record. The purchase desk presents each version as verified first-hand.",
        (("public/pwd3/record.py", "Fact"), ("loop/ledger.py", "Ledger.add"),
         ("loop/pwd6/evidence.py", "voices"), ("loop/pwd6/__init__.py", "StudyRecord._support"),
         ("loop/pwd6/__init__.py", "StudyRecord._state"), ("loop/pw4/desk.py", "submit"),
         ("loop/pw4/desk.py", "Desk.current")),
    ),
    "fields": Part(
        "Field readers", "Dates, units and sizes", "code", "code", BOTH,
        "Read quoted intervals, levels and changes in code. The purchase form checks a quote and "
        "quantity for an order whose scope is already known.",
        (("loop/when.py", "read"), ("loop/pwd5/periods.py", "periods"), ("loop/amount.py", "read"),
         ("loop/pwd5/__init__.py", "Reader.claim"), ("loop/pw4/desk.py", "submit")),
    ),
    "assistant": Part(
        "AI assistant", "File quoted claims", "human", "model", BOTH,
        "On Dr-CiK a model files quotes from supplied text or passes on a simulated reply. "
        "In the purchase study the rep’s assistant belongs to the simulation. The buyer calls no language model.",
        (("loop/form.py", "tool"), ("public/pwd4/assistant.py", "fill"), ("public/pwd5/collect.py", "file"),
         ("public/pwd4/assistant.py", "relay"), ("public/pwd6/contact.py", "People.exchange"),
         ("company/pw4/channel.py", "file_text")),
    ),
    "bid": Part(
        "Purchase request", "Bid, stock and cutoff", "page", "", P,
        "Start from a supplied order, a fixed allowance of spare cases and a supplier deadline.",
        (("evaluator/pw4/worlds.py", "monday"), ("loop/pw4/desk.py", "Desk.begin")),
    ),
    "directory": Part(
        "Owner lookup", "Field and region", "store", "code", P,
        "Trace the exposed quantity through the supplied directory to the stage and its one named owner.",
        (("chain.yaml", "retail:"), ("loop/pw4/prices.py", "Quote.locate")),
    ),
    "gap": Part(
        "Select a gap", "Missing or disputed", "code", "code", BOTH,
        "The buyer checks for a lead, an unresolved allocation and its owner. On Dr-CiK the strict "
        "selector estimates forecast impact and time left. Its study required a question with a broad fallback.",
        (("loop/pw4/desk.py", "Desk.propose"), ("loop/pwd6/__init__.py", "StudyRecord._worth"),
         ("loop/pwd6/__init__.py", "StudyRecord.questions"), ("public/pwd6/run.py", "run")),
    ),
    "ask": Part(
        "Ask the owner", "One missing field", "page", "code", BOTH,
        "The buyer sends one fixed question. The rep sees a tentative plan. Dr-CiK tested questions "
        "about individual fields. PWD4 simulated a series owner with supporting documents. PWD6 tested "
        "targeted and broad questions with each respondent. It selected fresh accounts, one size and "
        "broad fallbacks, with no named disputes.",
        (("loop/pw4/prices.py", "Quote.question"), ("evaluator/pw4/run.py", "conversation"),
         ("loop/ledger.py", "Ledger.questions"), ("public/pwd4/listen.py", "run"),
         ("loop/pwd6/__init__.py", "StudyRecord.reply"),
         ("public/pwd6/README.md", None)),
    ),
    "owner": Part(
        "Field owner", "Routine notes or replies", "human", "voice", BOTH,
        "A script fixes what the simulated rep knows and may disclose. A model words the replies. "
        "Ordinary messages can arrive without a question. On Dr-CiK, PWD4's simulated series owner "
        "and PWD6's respondents also answered in model-worded replies.",
        (("company/pw4/channel.py", "content"), ("company/pw4/channel.py", "say"),
         ("public/pwd4/person.py", "Desk.answer"), ("public/pwd6/contact.py", "People.exchange")),
    ),
    "book": Part(
        "Order book", "Dated postings", "store", "", P,
        "A booking seen by the cutoff takes priority over a report. A posting also permits a check after close.",
        (("loop/pw4/desk.py", "Desk.observe"), ("loop/pw4/desk.py", "Desk.state")),
    ),
    "belief": Part(
        "Bid forecast", "Chance of an order", "code", "code", P,
        "Update the bid probability from the standing report and assumed reliability, or use the booking. "
        "The buyer uses this calculation instead of a time-series model.",
        (("loop/pw4/desk.py", "Desk.state"), ("loop/pw4/prices.py", "update")),
    ),
    "price": Part(
        "Price a question", "Ask, wait or reserve?", "code", "code", P,
        "Compare possible replies, including a stale answer or silence, with keeping, buying, waiting "
        "or reserving. Charge both the fee and the interruption.",
        (("loop/pw4/prices.py", "prices"), ("loop/pw4/prices.py", "choose"),
         ("loop/pw4/desk.py", "Desk.propose")),
    ),
    "decide": Part(
        "Decide", "Keep or buy at cutoff", "code", "code", P,
        "Use the slot, deadline and latest eligible state. The earlier move may have reserved capacity "
        "or locked the decision already.",
        (("loop/pw4/desk.py", "Desk.propose"), ("loop/pw4/desk.py", "Desk.close")),
    ),
    "release": Part(
        "Release", "Cases committed", "page", "", P,
        "Return the quantity to the simulated company. No external order is placed.",
        (("loop/pw4/desk.py", "Desk.close"), ("evaluator/pw4/run.py", "monday")),
    ),
    "verify": Part(
        "Verify report", "Posting vs report", "code", "code", P,
        "Check the last standing report against the posting, even when the posting came first.",
        (("loop/pw4/desk.py", "Desk.feedback"),),
    ),
    "memory": Part(
        "Trust and memory", "Owner and gap", "store", "", P,
        "Set reliability by a fixed, uncalibrated rule for the next bid. A failed request can block a "
        "retry for the same gap. A new date creates a different gap.",
        (("loop/pw4/desk.py", "Desk.feedback"), ("loop/pwd5/needs.py", "Memory"),
         ("loop/pw4/desk.py", "Desk.begin"), ("loop/pw4/desk.py", "Desk.propose")),
    ),
    "systems": Part(
        "Company systems", "Sales, stock, invoices", "store", "", C,
        "Translate the generated exports to common tables and build a dated snapshot.",
        (("company/exports.py", "publish"), ("sources.py", "load_tables"), ("history.py", "history")),
    ),
    "checks": Part(
        "Read and check", "Reconcile totals", "code", "code", C,
        "Check each system and compare warehouse sales with posted invoices. The audit produces "
        "a status report. Weekly forecasting reads the dated tables independently.",
        (("trust.py", "reconcile"), ("trust.py", "_billing")),
    ),
    "weekly": Part(
        "Weekly forecast", "Supplied reports", "code", "code", C,
        "Apply supplied reports to demand or capacity. Carry withdrawals forward after contradictions. "
        "The separate annual simulation also received reports directly.",
        (("facts.py", "as_of"), ("forecast.py", "predict"), ("replay.py", "_issue"),
         ("outlook.py", "outlook"), ("evaluator/value.py", "simulate")),
    ),
    "plan": Part(
        "Draft the plan", "Propose quantities", "code", "code", C,
        "Use earlier errors for planning allowances. The planner can accept, edit or ignore the proposal. "
        "Replay defaults to acceptance when no reviewer is supplied. The separate annual simulation "
        "plans at plant and depot level.",
        (("plan.py", "quantities"), ("plan.py", "plan"), ("plan.py", "record_action"),
         ("replay.py", "origins"), ("replay.py", "settle"), ("supply.py", "Company.plan")),
    ),
    "dispatch": Part(
        "Dispatch plan", "Released quantities", "page", "", C,
        "Return the chosen plan for simulated fulfilment and cost accounting.",
        (("plan.py", "record_action"), ("scoring.py", "score")),
    ),
    "paired": Part(
        "Paired replay", "Rerun both plans", "code", "code", f"{C}, {P}",
        "Recompute each forecast and decision. In weekly replay omit an assertion and its revisions "
        "while holding other facts fixed. "
        "Purchase replay removes the reply thread while keeping the call and its cost.",
        (("replay.py", "replay_difference"), ("evaluator/pw4/reference.py", "matched")),
    ),
    "cost": Part(
        "Score outcomes", "Cost and error", "end", "code", f"{C}, {P}",
        "Compare weekly costs and absolute errors. The purchase evaluator settles missed sales, "
        "write-offs and contact costs. Neither result feeds the buyer.",
        (("scoring.py", "score"), ("replay.py", "replay_difference"),
         ("evaluator/pw4/score.py", "settle"), ("evaluator/pw4/score.py", "score_one")),
    ),
}
