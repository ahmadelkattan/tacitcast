"""Set text as outlines, so a figure looks the same in every viewer.

GitHub shows repository images under a policy that blocks embedded fonts, so
the figures carry their letters as shapes. Each figure also states its values
in plain text in its <desc>.
"""

import json
import re
from functools import lru_cache
from pathlib import Path

TABLE = Path(__file__).with_name("glyphs.json")


@lru_cache(maxsize=None)
def face(name):
    return Face(name, json.loads(TABLE.read_text())["faces"][name])


class Face:
    def __init__(self, name, data):
        self.name = name
        self.upm = data["upm"]
        self.cap = data["cap"]
        self.cmap = data["cmap"]
        self.glyphs = data["glyphs"]
        self.kern = data["kern"]
        self.liga = sorted(
            ((key.split(" "), glyph) for key, glyph in data["liga"].items()),
            key=lambda item: -len(item[0]),
        )

    def shape(self, text):
        """Glyph names with their pen positions, and the total advance."""
        text = typo(text)
        try:
            names = [self.cmap[ch] for ch in text]
        except KeyError as missing:
            raise ValueError(f"No glyph for {missing} in {text!r}") from None
        glyphs, i = [], 0
        while i < len(names):
            for parts, ligature in self.liga:
                if names[i : i + len(parts)] == parts:
                    glyphs.append(ligature)
                    i += len(parts)
                    break
            else:
                glyphs.append(names[i])
                i += 1
        placed, x = [], 0
        for i, glyph in enumerate(glyphs):
            placed.append((glyph, x))
            x += self.glyphs[glyph][0]
            if i + 1 < len(glyphs):
                x += self.kern.get(f"{glyph} {glyphs[i + 1]}", 0)
        return placed, x

    def width(self, text, size):
        return self.shape(text)[1] * size / self.upm


def typo(text):
    """Typographic apostrophes: a straight one after a letter becomes a curly one."""
    return re.sub(r"(?<=[A-Za-z])'", "\u2019", text)


def wrap(text, name, size, width):
    """Greedy line breaks at spaces."""
    f, lines, line = face(name), [], ""
    for word in text.split(" "):
        trial = f"{line} {word}" if line else word
        if line and f.width(trial, size) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    return [*lines, line] if line else lines


def balance(text, name, size, width):
    """As many lines as greedy wrapping needs, with breaks that even out their lengths."""
    lines = wrap(text, name, size, width)
    if len(lines) < 2:
        return lines
    f, words = face(name), text.split(" ")

    @lru_cache(maxsize=None)
    def best(start, count):
        if count == 1:
            rest = " ".join(words[start:])
            return f.width(rest, size), (rest,)
        found = (float("inf"), ())
        for end in range(start + 1, len(words) - count + 2):
            first = " ".join(words[start:end])
            w = f.width(first, size)
            if w > width:
                break
            tail_width, tail = best(end, count - 1)
            if max(w, tail_width) < found[0]:
                found = (max(w, tail_width), (first, *tail))
        return found

    return list(best(0, len(lines))[1])
