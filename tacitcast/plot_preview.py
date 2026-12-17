"""Draw the preview image for the repository page and for link previews.

    python plot_preview.py           write the three PNGs (needs Node and Playwright)
    python plot_preview.py --check   check all PNGs against the current drawing

The drawing takes its words from README.md and its steps from figures/overview.py.
Each PNG carries the SHA-256 of the SVG it was rendered from, so the check
needs no browser: it redraws the SVG and compares the hash and the size.
"""

import argparse
import hashlib
import os
import re
import shutil
import struct
import subprocess
import tempfile
import zlib
from pathlib import Path

from figures import overview
from figures.diagram import actor_key, flow_key, key, key_width
from figures.svg import Canvas
from figures.text import balance

ROOT = Path(__file__).resolve().parent
SIZES = {
    "github": (1280, 640, ROOT / "docs/preview-1280x640.png"),
    "post": (1200, 1500, ROOT / "docs/overview-1200x1500.png"),
    "linkedin": (1200, 627, ROOT / "site/preview-1200x627.png"),
}
REPOSITORY = "github.com/ahmadelkattan/tacitcast"
# Logical width of the portrait post, and the wide ring's top and bottom.
POST = 720
RING = (94, 471)  # The compact ring, from the person mark over Decide to the foot of step 9.
KEY = b"source-sha256"


def tagline():
    line = (ROOT.parent / "README.md").read_text(encoding="utf-8").splitlines()[2]
    return re.sub(r"\*\*(.+?)\*\*", r"\1", line).strip()


def brand(c, x, y, size):
    s = size / 44
    c.circle(x+10*s, y-15*s, 10*s, fill="paper", stroke="ink", width=2*s)
    c.circle(x+10*s, y-25*s, 3.8*s, fill="mark", stroke="onmark", width=1.5*s)
    c.text(x+32*s, y, "TacitCast", ("serif-semibold", size))


def draw(width, height, theme="light"):
    c = Canvas(width, height, theme, title=overview.TITLE, desc=tagline() + " " + overview.DESCRIPTION)
    c.rect(0, 0, width, height, fill="paper")
    if height > width:
        # The phone's two columns, compact and larger, with the whole key at the foot.
        w = POST
        s = width / w
        c.add(f'<g transform="scale({s:.6g})">')
        brand(c, 30, 52, 38)
        c.lines(w-30, 32, balance(tagline(), "serif", 18, 330), ("serif", 18), leading=22, anchor="end")
        c.line(30, 78, w-30, 78, stroke="rule")
        end = overview.portrait(c, w, top=82, post=True)
        c.line(30, end+20, w-30, end+20, stroke="rule")
        actor_key(c, 30, end+46)
        flow_key(c, 30, end+72)
        c.text(w-30, end+72, REPOSITORY, ("sans", 14), anchor="end", fill="ink2")
        if end + 84 > height / s:
            raise ValueError("The portrait cover does not fit the post")
        c.add("</g>")
    else:
        # The compact wide ring, scaled to fit between a masthead and the shared key.
        s = width / 1040
        h = height / s
        c.add(f'<g transform="scale({s:.6g})">')
        brand(c, 35, 64, 42)
        c.text(1008, 50, tagline(), ("serif", 21), anchor="end")
        c.text(1008, 75, REPOSITORY, ("sans", 17), anchor="end", fill="ink2")
        c.line(30, 90, 1010, 90, stroke="rule")
        top, bottom, (ring_top, ring_bottom) = 96, h - 58, RING
        k = min(1, (bottom - top) / (ring_bottom - ring_top))
        c.add(f'<g transform="translate({520 - 520*k:.6g} {top - ring_top*k:.6g}) scale({k:.6g})">')
        overview.wide(c, compact=True)
        c.add("</g>")
        c.line(30, h-50, 1010, h-50, stroke="rule")
        key(c, h-20, x=(1040 - sum(key_width(c))) / 2)
        c.add("</g>")
    return c.render()


def chunks(data):
    at = 8
    while at < len(data):
        length, kind = struct.unpack(">I4s", data[at : at + 8])
        yield kind, data[at + 8 : at + 8 + length], at, at + 12 + length
        at += 12 + length


def stamp(png, digest):
    """Insert a tEXt chunk with the source hash after the PNG header chunk."""
    end = next(stop for kind, _, _, stop in chunks(png) if kind == b"IHDR")
    body = KEY + b"\0" + digest.encode()
    chunk = struct.pack(">I", len(body)) + b"tEXt" + body + struct.pack(">I", zlib.crc32(b"tEXt" + body))
    return png[:end] + chunk + png[end:]


def inspect(png):
    size, digest = None, None
    for kind, body, _, _ in chunks(png):
        if kind == b"IHDR":
            size = struct.unpack(">II", body[:8])
        if kind == b"tEXt" and body.startswith(KEY + b"\0"):
            digest = body[len(KEY) + 1 :].decode()
    return size, digest


def rasterize(svg, width, height):
    node = shutil.which("node")
    if not node:
        raise SystemExit("Writing the PNGs needs Node with Playwright; --check does not")
    with tempfile.TemporaryDirectory() as folder:
        source, target = Path(folder) / "in.svg", Path(folder) / "out.png"
        source.write_text(svg, encoding="utf-8")
        subprocess.run(
            [node, str(ROOT / "figures/rasterize.js"), str(source), str(target), str(width), str(height)],
            check=True,
            env=os.environ,
        )
        return target.read_bytes()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="check the PNGs without a browser")
    args = parser.parse_args()
    for width, height, path in SIZES.values():
        svg = draw(width, height)
        digest = hashlib.sha256(svg.encode("utf-8")).hexdigest()
        label = path.relative_to(ROOT)
        if args.check:
            if not path.exists():
                raise SystemExit(f"{label} is missing")
            size, recorded = inspect(path.read_bytes())
            if size != (width, height) or recorded != digest:
                raise SystemExit(f"{label} was not rendered from the current drawing")
            print(f"{label} matches")
        else:
            path.write_bytes(stamp(rasterize(svg, width, height), digest))
