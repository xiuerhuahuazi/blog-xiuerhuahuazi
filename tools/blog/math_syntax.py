r"""Recognize explicit TeX delimiters in prose, never in literal code.

Single dollar follows conservative Pandoc-style whitespace/currency boundaries;
use \(...\) when ambiguity remains. No rendering or network here.
"""
from dataclasses import dataclass
import re

@dataclass(frozen=True)
class Formula:
    start: int
    end: int
    tex: str
    display: bool

def escaped(text, pos):
    count = 0
    while pos > 0 and text[pos-1] == "\\":
        pos -= 1
        count += 1
    return count % 2 == 1

def formulas(text, *, strict=False, ignored=()):
    if "$" not in text and r"\(" not in text and r"\[" not in text:
        return
    excluded = list(ignored) + [m.span() for m in re.finditer(r"(?i)(?:https?://|www\.)[^\s<>]+", text)]
    i = 0
    while i < len(text):
        stop = next((b for a,b in excluded if a <= i < b), None)
        if stop is not None:
            i = stop
            continue
        opener = next((x for x in (r"\(", r"\[", "$$", "$") if text.startswith(x, i) and not escaped(text, i)), None)
        if opener is None:
            i += 1
            continue
        closer = {r"\(": r"\)", r"\[": r"\]", "$$": "$$", "$": "$"}[opener]
        start = i + len(opener)
        if opener == "$" and (start >= len(text) or text[start].isspace()
                              or (i > 0 and re.match(r"[A-Za-z0-9_/$=&%:#.-]", text[i-1]))):
            i += 1
            continue
        j = start
        while True:
            j = text.find(closer, j)
            if j < 0:
                break
            if not escaped(text, j):
                break
            j += len(closer)
        if j < 0:
            if strict and opener != "$":
                raise ValueError("数学公式缺少结束标记 " + closer)
            i += len(opener)
            continue
        tex = text[start:j]
        end = j + len(closer)
        if opener == "$":
            # Don't cross a line, consume currency pairs like "$5 and $10",
            # or turn a bare numeric amount into math.
            if (not tex or tex[-1].isspace() or "\n" in tex or
                (end < len(text) and re.match(r"[A-Za-z0-9_$\{]",text[end])) or
                re.fullmatch(r"[0-9][0-9.,]*", tex.strip()) or
                re.match(r"^\d[\d.,]*\s+[A-Za-z\u4e00-\u9fff]", tex.strip())):
                i += 1
                continue
        if not tex.strip():
            i = end
            continue
        yield Formula(i, end, tex, opener in (r"\[", "$$"))
        i = end
