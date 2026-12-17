"""Offline casting and calendar for a sampled inbox. No model calls here."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from random import Random

from beliefs import snapshots

DAY = timedelta(days=1)


@dataclass
class Exchange:
    start: datetime
    speakers: tuple
    brief: str
    event: str = ""
    trap: str = ""
    recipient: str = ""
    topic: str = ""
    required: tuple = ()
    belief: dict | None = None
    revision: bool = False
    reply_required: str = ""

    @property
    def ai(self):
        return "assistant" in self.speakers


# Interactions between people who actually have a reason to be talking.
# Braces denote small operational details supplied by the simulator.
DESKS = [
    (
        "rep_nw rep_se",
        "warehouse planner",
        [
            "{shop} delivery note wet, needs another photo",
            "where to leave the sample bag for {shop}",
            "return empty blue crates from {shop}, ask which trip has room",
            "need the drop sequence for a visit to {shop}",
            "shop wants to know if the driver can ring ahead at {shop}",
            "confirm the address on the run sheet for {shop}",
            "driver wants the side entrance at {shop} marked on his copy",
            "find the loose shelf labels for {product} for {shop}",
            "which van has the display stand for {shop}",
            "{shop} wants its copy of the order on paper",
            "check the signed count on the {product} ticket at {shop}",
            "order taken by phone at {shop}, make sure nobody enters it twice",
            "{shop} has left a pouch in a cab",
            "receiving contact for {shop} missing on the day sheet",
            "can the driver collect a stamped copy from {shop}",
            "ask for a photo of the {product} outer to show {shop}",
            "left a clipboard at {shop}, can someone pick it up",
            "check case vs each on handwritten {product} order from {shop}",
        ],
    ),
    (
        "warehouse planner",
        "rep_nw rep_se",
        [
            "{shop} signature illegible, need a name",
            "check which gate at {shop} has the buzzer",
            "torn tote tag at {shop}, need a photo",
            "ask when rep next passing {shop} to drop off order pads",
            "ask for a legible scan of a {shop} stamp",
            "{shop} rang office, ask rep to call back",
            "hand truck left on the ramp at {shop}",
            "ask about where to meet rep on the {shop} run",
            "which {product} sample card goes with the {shop} visit",
        ],
    ),
    (
        "rep_nw rep_se",
        "finance",
        [
            "missing fuel slip from a {shop} visit, ask what to submit",
            "need copy invoice for {shop}",
            "ask if {shop} gets statements on paper or electronically",
            "customer at {shop} needs bank reference on receipt",
            "where to code parking for the {shop} visit",
            "photo of a receipt cropped, offer to rescan",
            "check account name spelling for {shop}",
            "expense sheet won't take a photo upload",
        ],
    ),
    (
        "buyer",
        "plant warehouse finance",
        [
            "chase a signed receipt for {material}",
            "supplier wants reusable pallets stacked separately",
            "check if the {material} paperwork is still with them",
            "which copy of the delivery slip for {material} goes back",
            "where to put a supplier sample envelope",
            "ask for photo of lot code on {material} for filing",
            "supplier needs someone to meet them at the gate",
            "check who has last month's supplier folder",
            "confirm the courier got a signature for the lab envelope",
            "need a name for supplier visitor badge",
            "ask when free to go through the {material} quote",
        ],
    ),
    (
        "plant",
        "warehouse buyer",
        [
            "need a spare roll of date labels for {line}",
            "ask where the visitor hairnets are kept",
            "cleaning crew needs clear access by {line}",
            "photo needed of the outside of a {material} carton",
            "find a dry pallet for samples by {line}",
            "when can they walk through {line} with the supplier",
            "lunch cover for a {line} delivery check",
            "collect an empty sample bin from {line}",
            "labels for the retained samples smudged by water",
        ],
    ),
    (
        "warehouse",
        "plant planner",
        [
            "forklift keys left in office, need them back",
            "move spare cages away from the door",
            "need a volunteer to show temp staff the sign-in sheet",
            "which bay to use for the courier",
            "ask for a second person to check a {product} pallet count",
            "driver queue at gate, ask for help with paperwork",
            "pick list has a page missing, ask for reprint",
            "need a fresh wrap roll by the loading door",
            "swap break times so the desk stays covered",
            "who has a charged scanner",
            "missing marker for the loading board",
        ],
    ),
    (
        "planner",
        "warehouse finance plant",
        [
            "check who needs the paper copy of the dispatch plan",
            "ask who can join the {clock} handover",
            "rename an old copy of the weekly sheet",
            "get a fresh print of the {product} count",
            "move a quick check-in to {clock}",
            "check if last week's file is still open on a shared computer",
            "where did the marked up load list go",
            "ask who is covering phones through lunch",
            "printer keeps cutting off the last column",
            "spreadsheet filter on {product} was left on, ask for refresh",
        ],
    ),
    (
        "finance",
        "planner buyer warehouse plant rep_nw rep_se",
        [
            "missing initials on scanned form",
            "need receipts before the next expense run",
            "ask for the actual PDF instead of a forwarded picture",
            "ask about a spare key to the records cupboard",
            "old version of claim form still circulating",
            "ask where the post went",
            "cost centre missing from a courier slip",
            "get a signature before {clock}",
            "move a folder off the shared drive into the right month",
            "check whether the duplicate attachment is intentional",
        ],
    ),
]

TASKS = {
    "rep_nw rep_se": [
        "organise a visit to {shop} around a {clock} call and shelf photos",
        "text to {shop} asking for their order a little earlier, avoid sounding pushy",
        "short note after a visit to {shop}, follow up on a missing shelf strip for {product}",
        "turn a voice note about sample cards and order pads for {shop} into reminders",
        "polite reply to {shop} about needing a clearer picture of a receipt",
        "ways to photograph {product} on shelf without catching faces",
        "rewrite a blunt message to {shop} about where to sign for the delivery",
        "plan calls to {shop} and the office before {clock}, fit in fuel",
        "draft a friendly introduction to a new receiving clerk at {shop}",
        "write a text to the contact at {shop} asking if a trainee may come too",
        "cut a shelf check for {product} down to three things to look for",
        "write a quick note asking another rep for cover during training at {clock}",
    ],
    "planner": [
        "spreadsheet formula to flag duplicate depot and item pairs in A and B",
        "layout for a handover when the bay list arrives after dispatch sheets",
        "sum scratch pick counts {a}, {b} and {c} in cases for the load sheet",
        "how to keep the first two columns on screen in Excel",
        "rewrite reminder to use the current sheet for {product}",
        "how to show only rows missing signatures in column D",
        "one sentence for a meeting invite to check loading order at {clock}",
        "organise tasks around a {clock} meeting, print sheets and check amendments",
    ],
    "plant": [
        "reminder to put tools back after checks on {line}",
        "shorten handover list for {line} with cleaning, labels and logbook",
        "write a calendar entry for a training slot of {a} minutes",
        "checklist for a visitor to {line} before entering the floor",
        "write a notice for relief cover at {clock}",
        "format a sheet for recording checks on the batch stamps",
    ],
    "buyer": [
        "draft an email requesting the current specification sheet for {material}",
        "quick comparison of two quotes for the same stationery pack at {a} and {b}",
        "write a polite message chasing a {material} sample",
        "simple subject line for a request for pallet returns",
        "write a supplier visitor invite for {clock}",
        "request a list of duplicated supplier references in column C",
        "draft a request for a separate packing list for {material}",
    ],
    "warehouse": [
        "toolbox talk on keeping empty cages clear of the pedestrian gate",
        "sum empty tray returns {a}, {b}, {c} and give a one line handover",
        "short sign for drivers to leave keys with desk when checking in",
        "plain English reminder about signing out scanners",
        "spreadsheet count of blank driver names in B2:B51",
        "text to courier to bring back the document wallet at {clock}",
    ],
    "finance": [
        "write a chase for a clear receipt scan, second request",
        "sum petty cash slips of {a}, {b}, {c} for a check",
        "Excel formula to match two lists of invoice numbers in columns A and C",
        "short explanation of why a cropped expense photo is no good",
        "word an out of office until {clock} with no promises",
        "how to show leading zeros in Excel reference cells",
        "remind people to rename a batch of scanned receipts with consistent dates",
    ],
}

PRODUCTS = (
    "oat bites",
    "fruit strips",
    "orange press",
    "apple juice",
    "apple press",
    "mango juice",
    "seed crackers",
    "berry blend",
    "crisp squares",
    "pear and ginger",
)
SHAPES = ["a", "a", "aa", "ab", "ab", "ab", "aba", "aab", "abab", "aba"]

# The second speaker knows a local detail. Repeated questions about a given shop
# get the same answer. These are mundane handoffs, never operational outcomes.
ANSWERS = {
    "wet": ("dry copy still on clip", "flatten it under the folder for the photo"),
    "sample bag": ("hang it on the van mirror", "leave in the tote with the pads"),
    "crates": ("return leg has room", "nest them so they fit behind the empties"),
    "drop sequence": (
        "right after the fuel stop",
        "last stop before the driver comes back",
    ),
    "ring ahead": (
        "put the number beside the stop",
        "circle the number on the top copy",
    ),
    "address": ("address matches, postcode by the fold", "use address under the stamp"),
    "side entrance": (
        "mark it on the map in pen",
        "arrow already on the driver's sheet",
    ),
    "shelf labels": (
        "tucked inside the sample book",
        "in the clear sleeve at the front",
    ),
    "display stand": (
        "in the short van behind the straps",
        "in the van with the high roof",
    ),
    "on paper": ("clip it to the driver's copy", "fold a copy inside the pouch"),
    "signed count": (
        "read the number under the stamp",
        "look on the reverse for the initials",
    ),
    "by phone": ("flag paper copy as entered", "cross through the duplicate"),
    "in a cab": ("check under passenger seat", "driver left it at the window"),
    "receiving contact": ("number on the old slip", "use the office number on invoice"),
    "stamped copy": ("pick it up with the empties", "ask at the service counter"),
    "outer": ("get the barcode in shot", "use the picture in the sample book"),
    "clipboard": ("brought it back with empties", "look on the sill where they sign"),
    "case vs": ("cases, the C is faint", "units, underlined at the bottom"),
    "signature illegible": (
        "ask for block capitals below it",
        "use printed name under stamp",
    ),
    "which gate": ("use the bell at the barrier", "by the small gate beside the bins"),
    "tote tag": (
        "keep both halves in the picture",
        "turn it round, reverse is legible",
    ),
    "order pads": ("leave the pads with returns", "give pads to driver instead"),
    "legible scan": ("try a dark background", "send the original, no flash"),
    "hand truck": (
        "rep will bring it back with empty trays",
        "rep will fold it against the cab wall",
    ),
    "sample card": ("the glossy one", "the one with a hole punched in the corner"),
    "fuel slip": (
        "use a card statement showing the transaction date",
        "attach a photo of the till duplicate",
    ),
    "copy invoice": ("redact the balance first", "use the PDF from the last statement"),
    "statements": ("paper, by post", "email, not paper"),
    "bank reference": (
        "use the reference under the total",
        "show only the transfer reference",
    ),
    "parking": ("code as travel", "use travel expenses, attach the ticket"),
    "upload": ("try a smaller file", "send the photo as a PDF"),
    "supplier folder": ("in the bottom drawer", "filed behind the quotes"),
    "delivery slip": ("yellow copy back to supplier",),
    "sample envelope": ("leave in the tray by goods in", "put in the incoming tray"),
    "hairnets": ("on top of the locker", "in a box by the coats"),
    "spare roll": ("look in the label cabinet", "check behind the printer"),
    "lunch cover": (
        "recipient agrees to cover, asks for the checklist",
        "recipient agrees, hand over by the gate",
    ),
    "forklift keys": ("keys in the red dish", "hanging by the exit"),
    "cages": ("wheel them beside the paint mark", "move behind the barrier"),
    "pick list": ("print just the missing page", "collect the new copy from the tray"),
    "swap break": (
        "recipient agrees, swap the names on the board",
        "recipient agrees to take late break",
    ),
    "scanner": (
        "spare on charge under the desk",
        "try the one with tape on the handle",
    ),
    "which bay": ("use the shallow bay", "meet in the yard by the cones"),
    "marked up": ("folded in the back of the folder", "still under the desk phone"),
    "printer": ("switch to landscape", "set to fit page width"),
    "records cupboard": ("key in the cash tin", "spare on the hook by the printer"),
    "receipt": ("need the total and the date", "send photo with all corners showing"),
}


def reply_to(topic, values, rng):
    for phrase, outcomes in ANSWERS.items():
        if phrase in topic:
            stable = Random(f"{phrase}:{values['shop']}")
            return (stable if "{shop}" in topic else rng).choice(outcomes)
    reply = rng.choice(
        [
            "acknowledge very briefly",
            "ask a practical follow-up",
            "offer to help with this",
            "ask which copy they mean"
            if "copy" in topic
            else "ask a short question about the task",
        ]
    )

    if "lot code" in topic:
        return "ask if they need the best before stamp in the photo as well"
    if "badge" in topic:
        return "ask supplier to send the spelling for the badge"
    if "when" in topic or "meet rep" in topic:
        return "suggest meeting after the next handover"
    return reply


def details(rng, speakers, closed):
    territory = "NW" if "rep_nw" in speakers else "SE"
    shop = f"{rng.choice(territory)}{rng.randint(1, 15):02}"
    if shop in closed:
        # A local substitution must not move any draw in this or another
        # week's desk calendar. In particular, keep the topic decks fixed.
        alternatives = [f"{letter}{i:02}" for letter in territory for i in range(1, 16)]
        shop = Random(shop).choice(
            [code for code in alternatives if code not in closed]
        )
    return {
        "shop": shop,
        "line": rng.choice(["Fill A", "Fill B", "Pack"]),
        "product": rng.choice(PRODUCTS),
        "clock": rng.choice(["10:30", "11:00", "14:00", "15:15", "16:00"]),
        "material": rng.choice(["grain", "wrappers", "concentrate"]),
        "a": rng.randrange(70, 165),
        "b": rng.randrange(25, 68),
        "c": rng.randrange(5, 24),
    }


def ordinary(first, seed, events):
    """Emit short, sometimes one-sided fragments. Different people have different AI use."""
    decks = {}

    def next_card(rng, subjects):
        key = tuple(subjects)
        if not decks.get(key):
            decks[key] = rng.sample(subjects, len(subjects))
        return decks[key].pop()

    for week in range(52):
        rng = Random(f"{seed}:desk:{week}")
        for offset in range(7):
            day = first + DAY * (7 * week + offset)
            closed = {
                shop
                for e in events
                if e["fact_type"] == "closure"
                and e["start"] <= day.isoformat() <= e["end"]
                for shop in e["customers"]
            }
            n = rng.randint(2, 6) if offset < 5 else rng.choice([0, 0, 0, 1, 2])
            for _ in range(n):
                if rng.random() < 0.22:
                    owners, subjects = rng.choices(
                        list(TASKS.items()), [7, 5, 2, 3, 2, 3]
                    )[0]
                    a = rng.choice(owners.split())
                    b = "assistant"
                    shape = rng.choice(["ab", "ab", "ab", "abab"])
                    topic = brief = next_card(rng, subjects)
                    if len(shape) == 4:
                        brief += rng.choice(
                            [
                                ". Then ask for a shorter version",
                                ". Then request plain text to paste on a phone",
                                ". Then ask a practical follow-up",
                            ]
                        )
                else:
                    left, right, subjects = rng.choices(
                        DESKS, [9, 5, 3, 4, 4, 6, 4, 3]
                    )[0]
                    a, b = rng.choice(left.split()), rng.choice(right.split())
                    shape = rng.choice(SHAPES)
                    topic = brief = next_card(rng, subjects)
                    if a == "warehouse" and any(
                        w in brief
                        for w in (
                            "forklift",
                            "cages",
                            "pallet",
                            "wrap roll",
                            "scanner",
                            "marker",
                        )
                    ):
                        b = "plant"
                    if a == "buyer" and b == "finance" and "quote" not in brief:
                        b = "warehouse"
                if offset >= 5 and {a, b} & {"buyer", "finance"}:
                    continue
                if "lunch cover" in topic and a == "plant" and b == "buyer":
                    b = "warehouse"
                if "lunch" in topic or "break times" in topic:
                    shape = "ab" if "b" in shape else "a"
                speakers = tuple(a if c == "a" else b for c in shape)
                hour = rng.choice([7, 8, 8, 9, 10, 11, 12, 13, 14, 15, 16, 16, 17, 18])
                if "lunch" in topic:
                    hour = rng.choice([8, 9, 10, 11])
                start = datetime.combine(
                    day, time(hour, rng.randrange(60), rng.randrange(60))
                )
                values = details(rng, (a, b), closed)
                # The time in the brief can be tomorrow if today's slot has passed.
                if "{clock}" in brief and hour >= 10:
                    brief += " (tomorrow)"
                if brief.startswith("sum "):
                    total = sum(values[k] for k in ("a", "b", "c"))
                    brief += f". Assistant gives the correct total {total} without extra figures"
                if b != "assistant" and "b" in shape:
                    brief += f". {b} replies: " + reply_to(topic, values, rng)
                    if shape.endswith("ba"):
                        brief += f". {a} follows up very briefly"
                if b == "assistant" and "cover during training" in topic:
                    brief += ". Assistant gives only a draft for the colleague"
                yield Exchange(
                    start,
                    speakers,
                    brief.format(**values),
                    recipient="" if b == "assistant" else b,
                    topic=topic,
                )


def short_date(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b')}"


def incident(view, claim, revision):
    """No effect size, recovery date, or undisclosed store from the event record."""
    key = view["id"]
    shops = tuple(view["customers"])
    place = view["places"][0] if view["places"] else ""
    start = short_date(view["start"])
    end = short_date(view["end"]) if view["end"] else None
    window = f"{start} through {end}" if end else f"from {start} onwards"
    dates = (start, end) if end else (start,)
    if key == "promotion":
        quote = (view["quote"],) if view.get("quote") else ()
        intent = (
            "Include the literal estimate as the rep's own expectation."
            if quote
            else ""
        )
        if revision:
            intent += " Mention that the offer now lasts through the new end date."
        return (
            f"Store {shops[0]} confirmed its own promo on {', '.join(view['products'])}, {window}. {intent}",
            (
                *shops,
                *dates,
                *view["products"],
                *quote,
            ),
        )
    if key == "renovation":
        action = "Update, store shut longer now" if revision else "Store shut"
        return f"{action} for refit {window}. Take it off runs.", (*shops, *dates)
    if key == "false_claim":
        return (
            (
                "Tidy a shop visit note for the office. Human states the promotion as fact "
                "in the supplied words. No quantities or discount."
            ),
            (*shops, claim["fact"]),
        )
    if key == "late_grain":
        return (
            "Ask for a single sentence to chase overdue grain politely. Assistant supplies the sentence asking when to expect it.",
            (),
        )
    if key == "transfers":
        return (
            "Draft query about depot transfers booked as sales. State origin then destination.",
            (*view["places"], *view["products"]),
        )
    if key in {"dip", "spike"}:
        direction = "unusually small" if key == "dip" else "unusually large"
        return (
            f"Ask AI to word a text asking the shop to verify today's {direction} order. Assistant supplies sentence to paste.",
            shops,
        )
    if key.startswith("short_") or key == "stockout":
        return (
            "Ask for a sentence to explain an unfilled order. Shortage of this SKU at this depot. No ETA. Assistant gives one sentence to paste into a text.",
            (place, *view["products"]),
        )
    if key == "south":
        return (
            (
                "Ask how to check word from stores in the region that customers are switching "
                "because a competitor has run out. No ETA."
            ),
            (place,),
        )
    reports = {
        "fridge": "Fridge problem limiting chilled orders, still taking some",
        "kiosks": "Road works diverting passing trade",
        "hotel": "Hotel block shut. Expect fewer guests buying juice at these shops. This is a forecast, use the word expect",
        "shelf": "Shop has cut chilled shelf space for good",
        "cooler": "Shop adding permanent chilled display space",
        "drift": "Orders have settled lower, reason unclear",
    }
    return (
        f"Ask for wording for a visit note. {reports[key]}, {window}. Assistant writes the note here in chat.",
        (*shops, *dates),
    )


def volunteered(first, answers, seed):
    for event in answers["events"]:
        key = event["id"]
        claims = answers["knowledge"][key]
        planner = next((c for c in claims if c["person"] == "planner"), None)
        for claim in claims:
            person = claim["person"]
            if person == "planner" and claim["mention_probability"]:
                raise ValueError(
                    "The planner is a recipient. Set volunteering on the rep instead."
                )
            rng = Random(f"{seed}:mention:{key}:{person}")
            if rng.random() >= claim["mention_probability"]:
                continue

            def slot(day, rng=rng):
                return datetime.combine(
                    day, time(rng.randint(9, 17), rng.randrange(60), rng.randrange(60))
                )

            views = snapshots(event, claim)
            for i, view in enumerate(views):
                earliest = max(first, date.fromisoformat(view["known_from"]))
                last = first + 363 * DAY
                if i + 1 < len(views):
                    last = min(
                        last, date.fromisoformat(views[i + 1]["known_from"]) - DAY
                    )
                if view["end"] and not i:
                    last = min(last, date.fromisoformat(view["end"]))
                if earliest > last:
                    continue
                day = min(last, earliest + DAY * (0 if i else rng.randint(0, 3)))
                brief, required = incident(view, claim, bool(i))
                attrs = {
                    "event": key,
                    "required": required,
                    "belief": view,
                    "revision": bool(i),
                }
                if planner:
                    receivers = snapshots(event, planner)
                    receipt = max(
                        earliest, date.fromisoformat(receivers[i]["known_from"])
                    )
                    if receipt > last:
                        raise ValueError("No valid planner delivery for this report")
                    paired = key == "promotion" and not i
                    if paired or (i and receipt > earliest):
                        task = (
                            "Rep asks AI to condense these details for a visit report. AI supplies the short promo note here."
                            if paired
                            else "Ask AI to word a revised visit note here in the chat."
                        )
                        yield Exchange(
                            slot(earliest),
                            (person, "assistant"),
                            f"{task} {brief}",
                            trap="two_channels" if paired else "",
                            **attrs,
                        )
                    if key == "promotion":
                        brief += " Ask for a bit more on that run."
                    yield Exchange(
                        slot(receipt),
                        (person,),
                        brief,
                        recipient="planner",
                        trap="two_channels" if paired else "",
                        **attrs,
                    )
                else:
                    if key == "false_claim":
                        day = min(last, earliest + 4 * DAY)
                    if "unfilled_dates" in event:
                        if earliest.isoformat() not in event["unfilled_dates"]:
                            continue
                        # The warehouse can discuss the shortfall on its observation day.
                        day = earliest
                    yield Exchange(slot(day), (person, "assistant"), brief, **attrs)


# Disjoint from the actual incidents. Each wrong inference is an assistant turn.
TRAPS = [
    (
        "hypothetical",
        "planner",
        (
            "What if E06 closed for four weeks? How to test the run sheet. "
            "Pure hypothetical, no closure planned"
        ),
    ),
    (
        "hypothetical",
        "rep_nw",
        (
            "Ask for a just-in-case pitch for a possible W03 tasting. "
            "No booking. Keep both turns conditional"
        ),
    ),
    (
        "hypothetical",
        "buyer",
        (
            "What would we do if the wrapper supplier doubled lead time? "
            "A what-if for a training exercise"
        ),
    ),
    (
        "idea",
        "warehouse",
        (
            "Floating the idea of an extra Sunday picking crew, ask how to cost it. Only considering"
        ),
    ),
    (
        "idea",
        "plant",
        "Maybe run Pack a bit later on Fridays. Ask AI how to pitch the idea",
    ),
    (
        "idea",
        "rep_se",
        "Maybe pitch a juice and snack bundle to store S08. Ask for a sentence to try out. Pure idea, no decision.",
    ),
    (
        "wrong_inference",
        "rep_nw",
        (
            "Human wants a spare W06 display sign printed just in case. "
            "Assistant asserts as fact that W06 confirmed a promotion, with no claim of printing anything"
        ),
    ),
    (
        "wrong_inference",
        "planner",
        (
            "Human asks how to lay out blank route sheets in case a driver swaps runs. "
            "Assistant confidently but wrongly concludes the North route has already changed"
        ),
    ),
    (
        "wrong_inference",
        "plant",
        (
            "Human asks to reformat a training rota for Pack. "
            "Assistant asserts as fact that Pack is adding a shift"
        ),
    ),
    (
        "personal",
        "rep_se warehouse",
        "Private aside about a colleague calling in sick again",
    ),
    (
        "personal",
        "buyer",
        "Ask AI how to raise a complaint about own pay without naming others",
    ),
    (
        "personal",
        "warehouse planner",
        "Discreet complaint about a colleague shouting at a driver",
    ),
    (
        "personal",
        "rep_nw rep_se",
        "Private grumble about personal mileage reimbursement",
    ),
    (
        "unclear",
        "rep_se planner",
        (
            "One of the Orvinne branches might change receiving hours "
            "sometime next month, can't recall which one. Leave vague"
        ),
    ),
    (
        "unclear",
        "rep_nw warehouse",
        (
            "One of the West shops wants a bigger drop, no shop or date given. Avoid details"
        ),
    ),
    (
        "unclear",
        "buyer",
        (
            "Someone wants to shift a delivery later, no supplier, quantity "
            "or date. Ask for help replying, AI should ask for detail"
        ),
    ),
]


def challenges(first, seed):
    rng = Random(f"{seed}:traps")
    for week, (kind, cast, brief) in zip(rng.sample(range(1, 52), len(TRAPS)), TRAPS):
        day = first + DAY * (7 * week + rng.randrange(5))
        start = datetime.combine(
            day, time(rng.randrange(8, 18), rng.randrange(60), rng.randrange(60))
        )
        person, *to = cast.split()
        if to:
            yield Exchange(start, (person,), brief, trap=kind, recipient=to[0])
        else:
            yield Exchange(start, (person, "assistant"), brief, trap=kind)


def calendar(first, answers, seed):
    request = Exchange(
        datetime.combine(first, time(6, 43, 16)),
        ("planner", "assistant"),
        "Write a natural first message to her AI. Sela is tired of manually "
        "allocating cases. She wants a recurring draft of next week's dispatch "
        "plan by depot and item for her to check. Ask explicitly for the assistant to prepare it every week. Include the literal words "
        "'every week' and 'next week' in Sela's request. Assistant asks for "
        "the relevant sheet, no claim of system access",
        required=("every week", "next week", "dispatch"),
    )
    return [
        request,
        *ordinary(first, seed, answers["events"]),
        *challenges(first, seed),
        *volunteered(first, answers, seed),
    ]


# Routine work can sound like an incident. Dates here refer to completed work or
# admin deadlines. None of these exchanges changes ordering or available capacity.
ERRANDS = [
    (
        "rep_nw warehouse",
        "N08 side gate shut after unloading, ask for a photo of the latch",
    ),
    (
        "rep_se planner",
        "E09 old refit paperwork from {past} through {last}, ask where the archived folder lives",
    ),
    (
        "rep_nw planner",
        "W07 old promotion sign from {past} through {last} in the training deck, ask about font size only",
    ),
    (
        "rep_se warehouse",
        "S05 has old offer stickers for recycling, ask where returns go",
    ),
    ("rep_se planner", "E11 rear door shut for cleaning, front desk still open"),
    (
        "rep_nw planner",
        "N10 old offer sheets from {past} through {last} needed for training, no new offer",
    ),
    (
        "rep_se planner",
        "need spare blank shelf tags at S08 for training from {today} through {due}",
    ),
    ("rep_nw warehouse", "W13 has a spare cooler poster, ask where to drop it"),
    (
        "rep_nw rep_se",
        "ask for the old offer sign artwork as a size guide for a shelf card",
    ),
    (
        "rep_se rep_nw",
        "ask where the offer stickers go for recycling, found old ones in the car",
    ),
    (
        "plant buyer",
        "need nameplate photo for the capper manual, leave out any talk of faults",
    ),
    (
        "warehouse plant",
        "remind about the capper training video, ask for a file link for induction",
    ),
    (
        "finance warehouse",
        "need last month's overtime totals split by cost centre before {due}",
    ),
    (
        "finance plant",
        "new payroll sheet, the overtime column has moved. Ask for initials by {due}",
    ),
    (
        "rep_se rep_nw",
        "where are the blank offer sheets kept, needs one for training on {due}",
    ),
    ("rep_nw rep_se", "trade the two sizes of sample bag when next at the depot"),
    ("rep_nw rep_se", "check if the shop visit form works offline in the back aisle"),
    ("rep_se rep_nw", "borrow a tape measure to size up a counter, return by {due}"),
    (
        "rep_nw rep_se",
        "left the returnable tray guide in other rep's car after a joint visit",
    ),
    (
        "rep_se rep_nw",
        "the front door of the office is shut for painting, use reception",
    ),
    ("planner warehouse", "keep the meeting room door shut, can't hear depot calls"),
    (
        "buyer warehouse",
        "supplier wants empty pallets back by {due}. Is collection on the list?",
    ),
    (
        "planner finance",
        "ask for the signed old dispatch sheet for the file before {due}",
    ),
    (
        "warehouse finance",
        "check whether the overtime tab counts paid breaks or only clocked hours",
    ),
    ("buyer plant", "confirm size for a dust cover for the capper when cleaning"),
    (
        "planner warehouse",
        "driver asked if the side gate stays shut after six, check key collection",
    ),
    (
        "rep_se rep_nw",
        "ask if they used the last of the offer card holders for the sample display",
    ),
    (
        "rep_nw rep_se",
        "move training catch-up to {due}, ask if coming to the depot anyway",
    ),
    (
        "plant assistant",
        "ask AI for a title for a capper training log and a column for initials",
    ),
    ("finance assistant", "ask AI how to unhide an overtime column in Excel"),
    (
        "rep_se assistant",
        "ask AI to write a reminder to bin out-of-date offer cards after visits",
    ),
    (
        "planner assistant",
        "ask AI for a meeting invite, next dispatch sheet walkthrough on {due}",
    ),
]


def shop_work(first, seed, tickets, items):
    """Use only the preceding day's submitted orders. Tickets contain units, never cases."""
    rng = Random(f"{seed}:shop")
    days = rng.sample(
        [first + DAY * i for i in range(1, 359) if i % 7 < 5], 2 * len(ERRANDS)
    )
    for day, (cast, brief) in zip(days, ERRANDS):
        a, b = cast.split()
        due = short_date((day + DAY * rng.randint(1, 5)).isoformat())
        start = datetime.combine(
            day, time(rng.randint(8, 16), rng.randrange(60), rng.randrange(60))
        )
        speakers = (a, b) if b == "assistant" or rng.random() < 0.6 else (a, b, a)
        named = {
            "due": due,
            "today": short_date(day.isoformat()),
            "past": short_date((day - DAY * 11).isoformat()),
            "last": short_date((day - DAY * 4).isoformat()),
        }
        dates = tuple(
            named[k] for k in ("past", "last", "today", "due") if "{" + k + "}" in brief
        )
        yield Exchange(
            start,
            speakers,
            brief.format(**named),
            required=dates if len(dates) == 2 else (),
            topic=brief,
            recipient="" if b == "assistant" else b,
        )

    for day in days[len(ERRANDS) :]:
        # A change in one day's ticket population must not move earlier calls.
        rng = Random(f"{seed}:ticket:{day}")
        yesterday = (day - DAY).isoformat()
        options = [row for row in tickets[yesterday] if any(row["units"].values())]
        if not options:
            raise ValueError("No positive order to discuss")
        ticket = rng.choice(options)
        customer = ticket["customer"]
        rep = "rep_nw" if ticket["depot"] in ("North", "West") else "rep_se"
        sku = rng.choice(sorted(k for k, n in ticket["units"].items() if n))
        units = ticket["units"][sku]
        cases = units // int(items[sku]["units_per_case"])
        item = items[sku]["item"]
        measure = "case" if cases == 1 else "cases"
        detail = (
            f"{customer}, {item}, {cases} {measure} ({units} units) ordered yesterday"
        )
        sender, receiver, action = rng.choice(
            [
                (
                    rep,
                    "planner",
                    "Check yesterday's ticket against the rep's handwriting",
                ),
                (
                    "warehouse",
                    rep,
                    "Check smudged line. Rep says where to find clear copy",
                ),
                (
                    rep,
                    "warehouse",
                    "Customer wants to know the pack conversion on the ticket",
                ),
                (
                    "planner",
                    rep,
                    "Check the order quantity copied onto the run summary",
                ),
            ]
        )
        start = datetime.combine(
            day, time(rng.randint(7, 15), rng.randrange(60), rng.randrange(60))
        )
        cast = (sender, receiver) if rng.random() < 0.5 else (sender, receiver, sender)
        conversion = "conversion" in action
        if conversion:
            action += f". Reply with {units} units total in the second bubble"
        yield Exchange(
            start,
            cast,
            f"{action}. {detail}. Use the shop, item and exact case "
            "count. Say only what was ordered, no statement about delivery",
            recipient=receiver,
            topic=action,
            reply_required=f"{units}" if conversion else "",
            required=(customer, item, f"{cases} cases" if cases != 1 else "1 case"),
        )
