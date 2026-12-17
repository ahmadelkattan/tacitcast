"""A small SVG canvas: shapes, icons and outlined text in one palette."""

from html import escape

from .icons import ICONS
from .style import THEMES, TYPE
from .text import face, wrap


def num(value):
    """Short, stable coordinates."""
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def signed(value, places=2):
    """A signed number with a true minus sign."""
    return f"{value:+.{places}f}".replace("-", "−")


class Canvas:
    def __init__(self, width, height, theme, *, title, desc):
        self.width, self.height = width, height
        self.palette = THEMES[theme]
        self.title, self.desc = title, desc
        self.body, self.defs = [], {}

    def color(self, key):
        return self.palette.get(key, key) if key else "none"

    def add(self, markup):
        self.body.append(markup)

    def _paint(self, fill, stroke, width, dash, extra=""):
        out = f' fill="{self.color(fill)}"'
        if stroke:
            out += f' stroke="{self.color(stroke)}" stroke-width="{num(width)}"'
            if dash:
                out += f' stroke-dasharray="{dash}"'
        return out + extra

    def rect(self, x, y, w, h, *, r=0, fill=None, stroke=None, width=1, dash=None):
        radius = f' rx="{num(r)}"' if r else ""
        self.add(
            f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}"{radius}'
            + self._paint(fill, stroke, width, dash)
            + "/>"
        )

    def circle(self, cx, cy, r, *, fill=None, stroke=None, width=1, dash=None):
        self.add(
            f'<circle cx="{num(cx)}" cy="{num(cy)}" r="{num(r)}"'
            + self._paint(fill, stroke, width, dash)
            + "/>"
        )

    def path(self, d, *, fill=None, stroke="ink", width=1.5, dash=None, cap="round"):
        joins = f' stroke-linecap="{cap}" stroke-linejoin="round"' if stroke else ""
        self.add(f'<path d="{d}"' + self._paint(fill, stroke, width, dash, joins) + "/>")

    def line(self, x1, y1, x2, y2, *, stroke="ink", width=1.5, dash=None, cap="round"):
        self.path(
            f"M{num(x1)} {num(y1)}L{num(x2)} {num(y2)}",
            stroke=stroke,
            width=width,
            dash=dash,
            cap=cap,
        )

    def icon(self, name, x, y, size=24, *, stroke="ink", width=1.5):
        """Draw an icon with its top-left corner at x, y."""
        k = size / 24
        self.add(
            f'<path transform="matrix({k:.6g} 0 0 {k:.6g} {num(x)} {num(y)})" d="{ICONS[name]}"'
            f' fill="none" stroke="{self.color(stroke)}" stroke-width="{num(width / k)}"'
            ' stroke-linecap="round" stroke-linejoin="round"/>'
        )

    def measure(self, text, style="label"):
        name, size = TYPE[style] if isinstance(style, str) else style
        return face(name).width(text, size)

    def text(self, x, y, text, style="label", *, fill="ink", anchor="start"):
        """Set one line on a baseline at y. Returns its width."""
        name, size = TYPE[style] if isinstance(style, str) else style
        f = face(name)
        placed, advance = f.shape(text)
        width = advance * size / f.upm
        x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
        k = size / f.upm
        uses = []
        for glyph, offset in placed:
            if not f.glyphs[glyph][1]:
                continue
            ident = f"{name}-{glyph}"
            self.defs.setdefault(ident, f.glyphs[glyph][1])
            at = f' x="{offset}"' if offset else ""
            uses.append(f'<use href="#{ident}"{at}/>')
        self.add(
            f'<g transform="matrix({k:.6g} 0 0 {-k:.6g} {num(x)} {num(y)})"'
            f' fill="{self.color(fill)}">' + "".join(uses) + "</g>"
        )
        return width

    def lines(self, x, y, rows, style="label", *, leading=None, fill="ink", anchor="start"):
        size = (TYPE[style] if isinstance(style, str) else style)[1]
        step = leading or round(size * 1.35)
        for i, row in enumerate(rows):
            self.text(x, y + i * step, row, style, fill=fill, anchor=anchor)
        return y + (len(rows) - 1) * step

    def para(self, x, y, text, width, style="label", **kw):
        name, size = TYPE[style] if isinstance(style, str) else style
        return self.lines(x, y, wrap(text, name, size, width), style, **kw)

    def render(self):
        defs = "".join(f'<path id="{k}" d="{v}"/>' for k, v in sorted(self.defs.items()))
        head = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{self.height}"'
            f' viewBox="0 0 {self.width} {self.height}" role="img"'
            ' aria-labelledby="title desc">'
        )
        return "\n".join(
            [
                head,
                f'<title id="title">{escape(self.title)}</title>',
                f'<desc id="desc">{escape(self.desc)}</desc>',
                f"<defs>{defs}</defs>",
                *self.body,
                "</svg>",
                "",
            ]
        )
