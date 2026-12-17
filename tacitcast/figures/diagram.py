"""Visual conventions shared by both levels of the architecture and the previews."""

import math

from .svg import num

ACTORS = {
    "person": "Person",
    "model": "Language model",
    "forecast": "Forecast model",
    "code": "Code",
    "both": "Language model and code",
    "voice": "Simulated person, replies worded by a language model",
    "": "Data",
}
# Who acts, drawn. A plain box is code, so code gets no icon.
ICONS = {
    "": (), "code": (), "forecast": ("forecast",), "model": ("model",),
    "both": ("model",), "person": ("person",),
    # A simulated person whose replies a model worded: drawn as a person, and the captions say so.
    "voice": ("person",),
}
KEY = {"person": "Person", "model": "Language model or agent", "forecast": "Forecast model"}
CODE = "Plain box: code"
# The agent is drawn larger than the person, as agentic papers draw it, to mark
# where a language model works.
SCALE = {"model": 1.35}


def actors(c, symbols, x, middle, size, *, stroke="ink", width=1.6, gap=5):
    """Draw actor icons left to right, centred on `middle`. Returns the end."""
    for symbol in symbols:
        s = size * SCALE.get(symbol, 1)
        c.add(f'<g data-actor="{symbol}">')
        c.icon(symbol, x, middle - s / 2, s, stroke=stroke, width=width)
        c.add("</g>")
        x += s + gap
    return x


def span(c, symbols, size, gap=5):
    return sum(size * SCALE.get(s, 1) + gap for s in symbols)

def arrow(c, *points, feedback=False, weight=1.6):
    """Directed, right-angle connectors. Mark intentional crossings in each layout."""
    colour = "ink2" if feedback else "ink"
    (a, b), (x, y) = points[-2:]
    t = math.atan2(y - b, x - a)
    k = min(1.2, max(1, weight / 2))  # Heavier heads, but short runs keep a visible shaft.
    dx, dy = k * math.cos(t), k * math.sin(t)
    # A heavy line stops inside its head, so the round cap cannot poke past the tip.
    end = [(x - 4 * dx, y - 4 * dy)] if k > 1 else [(x, y)]
    d = "M" + "L".join(f"{num(px)} {num(py)}" for px, py in (*points[:-1], *end))
    c.path(d, stroke=colour, width=weight, dash="5 4" if feedback else None)
    c.path(
        f"M{x} {y}l{num(-8*dx+4*dy)} {num(-8*dy-4*dx)}l{num(-8*dy)} {num(8*dx)}Z",
        stroke=None, fill=colour,
    )


def label(c, x, y, text, font="small"):
    w = c.measure(text, font)
    c.rect(x - w / 2 - 5, y - 14, w + 10, 19, fill="paper")
    c.text(x, y, text, font, fill="ink2", anchor="middle")


def document(c, x, y, w, h, *, stack=False):
    """Folded corner for inputs and products, stacked sheets for collections."""
    if stack:
        c.rect(x+5, y-5, w, h, fill="paper", stroke="ink3", width=1.2)
    c.path(f"M{x} {y}h{w-14}l14 14v{h-14}h-{w}ZM{x+w-14} {y}v14h14",
           fill="paper", stroke="ink2", width=1.3)


def store(c, x, y, w, h, *, record=False):
    r = w / 2
    c.path(f"M{x} {y+9}a{r} 9 0 0 1 {w} 0v{h-18}a{r} 9 0 0 1 -{w} 0Z",
           fill="ink" if record else "fill", stroke="ink", width=1.4)
    c.path(f"M{x} {y+9}a{r} 9 0 0 0 {w} 0", stroke="paper" if record else "ink2", width=1.1)


def code_box(c, x, y):
    """The key's swatch for code: a plain box."""
    c.rect(x+1, y-12, 18, 13, r=3, fill="paper", stroke="ink", width=1.2)


def actor_key(c, x, y, narrow=False, *, wrap=2):
    """Person, agent, forecast model and plain box. On phones, `wrap` items per line."""
    start = x
    for i, name in enumerate((*KEY, "code")):
        if name == "code":
            code_box(c, x, y)
            x += 24 + c.text(x+24, y, CODE, "small") + 12
        else:
            # The larger agent takes a wider slot, so its label keeps the same gap.
            s = 19 * SCALE.get(name, 1)
            slot = max(19, s)
            c.icon(name, x + (slot - s) / 2, y - 6 - s / 2, s, width=1.4)
            x += slot + 4 + c.text(x+slot+4, y, KEY[name], "small") + 12
        if narrow and (i + 1) % wrap == 0 and i < 3:
            x, y = start, y+24
    return x


def key_width(c):
    """Width of the actor and flow keys on one line each."""
    a = sum(max(19, 19 * SCALE.get(n, 1)) + 4 + c.measure(KEY[n], "small") + 12 for n in KEY)
    a += 24 + c.measure(CODE, "small")
    f = sum(29 + c.measure(t, "small") + 12 for t in ("Flow", "Feedback")) + 21 + c.measure("Owner and assistant", "small")
    return a, f


def flow_key(c, x, y):
    for text, feedback in (("Flow", False), ("Feedback", True)):
        arrow(c, (x, y-5), (x+24, y-5), feedback=feedback)
        x += 29 + c.text(x+29, y, text, "small") + 12
    c.rect(x, y-13, 16, 14, fill="mark2", r=3, stroke="ink", width=1.1)
    c.text(x+21, y, "Owner and assistant", "small")


def key(c, y, narrow=False, *, x=None, right=None):
    """The same symbols and colour meanings in the cover and the close-up.

    Wide figures set the key in two lines that end at `right`. Phones stack it.
    """
    if narrow:
        x = 14 if x is None else x
        actor_key(c, x, y, narrow=True)
        flow_key(c, x, y+48)
        return
    a, f = key_width(c)
    if right is not None:
        actor_key(c, right - a, y - 11)
        flow_key(c, right - f, y + 11)
        return
    end = actor_key(c, x, y)
    flow_key(c, end, y)
