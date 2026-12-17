"""Subset the two typefaces used by the figures and the page.

    python -m figures.fonts FOLDER LICENSE

FOLDER holds the Linux Libertine G and Linux Biolinum G TrueType files and
LICENSE the distribution's licence text, which includes their notice. The
subsets are renamed, as the Open Font License requires of a modified version,
and written to site/fonts with the licence. The figure scripts read
figures/glyphs.json instead, so drawing a figure needs no font library.
Requires fontTools and brotli.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "site/fonts"
GLYPHS = ROOT / "figures/glyphs.json"

# Served name, source file, family, CSS weight.
FACES = {
    "serif": ("LinLibertine_R_G.ttf", "TacitCast Serif", 400),
    "serif-semibold": ("LinLibertine_RZ_G.ttf", "TacitCast Serif", 600),
    "sans": ("LinBiolinum_R_G.ttf", "TacitCast Sans", 400),
    "sans-bold": ("LinBiolinum_RB_G.ttf", "TacitCast Sans", 700),
}
STYLE = {400: "Regular", 600: "Semibold", 700: "Bold"}

PAGE_TEXT = (
    [*range(0x20, 0x7F), *range(0xA0, 0x100)]
    + [0x2007, 0x2009, 0x200A, 0x2011, 0x202F]
    + [*range(0x2012, 0x2016), *range(0x2018, 0x201F), 0x2022, 0x2026]
    + [0x2032, 0x2033, 0x2039, 0x203A, 0x2044, 0x20AC]
    + [0x2190, 0x2191, 0x2192, 0x2193, 0x2212, 0x2248, 0x2264, 0x2265]
)
FIGURE_TEXT = "".join(map(chr, range(0x20, 0x7F))) + "  –—‘’“”…−×·→←≤≥≈±°%"
SCALE = 0.25  # store outlines at 512 units to the em; plenty for figures
FEATURES = ["kern", "liga", "ccmp", "locl", "mark", "mkmk", "case", "lnum", "onum", "pnum", "tnum"]
NOTICE = (
    "Derived from Linux Libertine G and Linux Biolinum G, Copyright (c) 2003-2006 "
    "Philipp H. Poll. Subset and renamed. Licensed under the SIL Open Font License 1.0."
)


def rename(font, family, weight):
    style = STYLE[weight]
    ribbi = style in ("Regular", "Bold")
    names = {
        1: family if ribbi else f"{family} {style}",
        2: style if ribbi else "Regular",
        3: f"{family.replace(' ', '')}-{style}",
        4: f"{family} {style}",
        6: f"{family.replace(' ', '')}-{style}",
        16: family,
        17: style,
    }
    table = font["name"]
    keep = {0, 5, 8, 9, 13, 14}
    table.names = [n for n in table.names if n.nameID in keep]
    for nid, text in names.items():
        table.setName(text, nid, 3, 1, 0x409)
    table.setName(NOTICE, 10, 3, 1, 0x409)
    font["OS/2"].usWeightClass = weight


def substitutions(font, tag):
    """Single substitutions a feature makes, for the default script."""
    gsub = font["GSUB"].table
    out = {}
    for record in gsub.FeatureList.FeatureRecord:
        if record.FeatureTag != tag:
            continue
        for index in record.Feature.LookupListIndex:
            for sub in gsub.LookupList.Lookup[index].SubTable:
                sub = getattr(sub, "ExtSubTable", sub)
                if hasattr(sub, "mapping"):
                    out.update(sub.mapping)
    return out


def ligatures(font, glyphs):
    gsub = font["GSUB"].table
    out = {}
    for record in gsub.FeatureList.FeatureRecord:
        if record.FeatureTag != "liga":
            continue
        for index in record.Feature.LookupListIndex:
            for sub in gsub.LookupList.Lookup[index].SubTable:
                sub = getattr(sub, "ExtSubTable", sub)
                for first, ligs in getattr(sub, "ligatures", {}).items():
                    if first != "f":
                        continue
                    for lig in ligs:
                        parts = [first, *lig.Component]
                        if all(p in glyphs for p in parts):
                            out[" ".join(parts)] = lig.LigGlyph
    return out


def kerning(font, glyphs):
    gpos = font["GPOS"].table
    pairs = {}
    for record in gpos.FeatureList.FeatureRecord:
        if record.FeatureTag != "kern":
            continue
        for index in record.Feature.LookupListIndex:
            for sub in gpos.LookupList.Lookup[index].SubTable:
                sub = getattr(sub, "ExtSubTable", sub)
                if type(sub).__name__ != "PairPos":
                    continue
                cover = sub.Coverage.glyphs
                if sub.Format == 1:
                    for left, pairset in zip(cover, sub.PairSet):
                        if left not in glyphs:
                            continue
                        for pv in pairset.PairValueRecord:
                            value = getattr(pv.Value1, "XAdvance", 0) if pv.Value1 else 0
                            if value and pv.SecondGlyph in glyphs:
                                pairs.setdefault(f"{left} {pv.SecondGlyph}", value)
                elif sub.Format == 2:
                    first = sub.ClassDef1.classDefs
                    second = sub.ClassDef2.classDefs
                    rights = sorted(glyphs)
                    for left in cover:
                        if left not in glyphs:
                            continue
                        row = sub.Class1Record[first.get(left, 0)]
                        for right in rights:
                            rec = row.Class2Record[second.get(right, 0)]
                            value = getattr(rec.Value1, "XAdvance", 0) if rec.Value1 else 0
                            if value:
                                pairs.setdefault(f"{left} {right}", value)
    return pairs


def outline(font, names):
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen

    glyphset = font.getGlyphSet()
    hmtx = font["hmtx"]
    out = {}
    for name in names:
        pen = SVGPathPen(glyphset, ntos=lambda v: str(round(v)))
        glyphset[name].draw(TransformPen(pen, (SCALE, 0, 0, SCALE, 0, 0)))
        out[name] = [round(hmtx[name][0] * SCALE), pen.getCommands()]
    return out


def table(font):
    cmap = font.getBestCmap()
    tnum = substitutions(font, "tnum")
    chars = {}
    for ch in FIGURE_TEXT:
        name = cmap.get(ord(ch))
        if name is None:
            continue
        chars[ch] = tnum.get(name, name) if ch.isdigit() else name
    names = set(chars.values())
    liga = ligatures(font, names)
    names |= set(liga.values())
    os2 = font["OS/2"]
    return {
        "upm": round(font["head"].unitsPerEm * SCALE),
        "ascent": round(os2.sTypoAscender * SCALE),
        "descent": round(os2.sTypoDescender * SCALE),
        "cap": round(font["glyf"]["H"].yMax * SCALE),
        "x": round(font["glyf"]["x"].yMax * SCALE),
        "cmap": chars,
        "liga": liga,
        "kern": {
            k: round(v * SCALE)
            for k, v in sorted(kerning(font, names).items())
            if round(v * SCALE)
        },
        "glyphs": outline(font, sorted(names)),
    }


def licence(source):
    text = Path(source).read_text(encoding="utf-8")
    start = text.index("## Linux Libertine G and Linux Biolinum G")
    end = text.index("## Libre Hebrew", start)
    lines = [line.strip() for line in text[start:end].splitlines()]
    body, para = [], []
    for line in lines[1:]:
        if line:
            para.append(line)
        elif para:
            body.append(" ".join(para))
            para = []
    if para:
        body.append(" ".join(para))
    return (
        "The fonts in this folder are subsets of Linux Libertine G and Linux Biolinum G,\n"
        "renamed TacitCast Serif and TacitCast Sans as the licence requires of a\n"
        "modified version. figures/glyphs.json holds outlines from the same fonts.\n\n"
        + "\n\n".join(body).replace("Jump to GPL version 2 ", "")
        + "\n"
    )


def main(folder, notice):
    from fontTools import subset
    from fontTools.ttLib import TTFont

    FONTS.mkdir(parents=True, exist_ok=True)
    glyphs = {"notice": NOTICE, "faces": {}}
    for served, (file, family, weight) in FACES.items():
        path = Path(folder) / file
        font = TTFont(path)
        glyphs["faces"][served] = table(font)
        options = subset.Options()
        options.layout_features = FEATURES
        options.drop_tables += ["Silf", "Glat", "Gloc", "Feat", "Sill", "FFTM", "MATH", "DSIG"]
        options.hinting = False
        options.name_IDs = ["*"]
        options.name_languages = ["*"]
        options.flavor = "woff2"
        sub = subset.Subsetter(options)
        sub.populate(unicodes=PAGE_TEXT)
        sub.subset(font)
        rename(font, family, weight)
        font.flavor = "woff2"
        font.save(FONTS / f"{served}.woff2")
    GLYPHS.write_text(json.dumps(glyphs, separators=(",", ":"), sort_keys=True) + "\n")
    (FONTS / "LICENSE.txt").write_text(licence(notice))


if __name__ == "__main__":
    main(*sys.argv[1:3])
