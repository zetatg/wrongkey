"""Keyboard-layout conversion, auto-detection and brute-force cracking.

A layout is 47 physical keys, each with a normal and a shifted character. Converting text
from layout A to layout B means: find the key (and shift state) that produced each character
on A, and output what that same key produces on B. That's exactly what happens when you type
with the wrong layout switched on — and it's also a simple substitution cipher.
"""
from __future__ import annotations

import json
import math
import time
from dataclasses import dataclass
from pathlib import Path

DATA = json.loads((Path(__file__).resolve().parent / "data.json").read_text(encoding="utf-8"))
LAYOUTS = {l["id"]: l for l in DATA["layouts"]}
ORDER = [l["id"] for l in DATA["layouts"]]
LANGS = DATA["languages"]
LETTERS = set("".join(v["alphabet"] for v in LANGS.values()))
WORD_BONUS = 2.0   # per letter, for a whole word that's in the language's common-word list
FOREIGN = -6.0     # per letter that isn't in the language's alphabet at all
PRIOR = {"en": 0.0, "ru": 0.0, "kk": 0.0}  # main audience; every other language gets OTHER_PRIOR
OTHER_PRIOR = -0.5
MARGIN = 0.3       # a fix has to beat the text-as-typed by this much to be suggested


def _keymap(layout):
    m = {}
    for shift, chars in ((0, layout["normal"]), (1, layout["shift"])):
        for i, ch in enumerate(chars):
            m.setdefault(ch, (i, shift))
    return m


KEYMAPS = {lid: _keymap(l) for lid, l in LAYOUTS.items()}


def convert(text: str, src: str, dst: str) -> str:
    """Retype `text` as if the same keys had been pressed with layout `dst` instead of `src`."""
    if src not in LAYOUTS or dst not in LAYOUTS:
        raise KeyError(f"unknown layout: {src if src not in LAYOUTS else dst}")
    m, out = KEYMAPS[src], LAYOUTS[dst]
    res = []
    for ch in text:
        hit = m.get(ch)
        res.append((out["shift"] if hit[1] else out["normal"])[hit[0]] if hit else ch)
    return "".join(res)


# --- language scoring ------------------------------------------------------------------

def _model(lang):
    counts, totals = {}, {}
    for w in lang["words"]:
        seq = "^" + w + "$"
        for a, b in zip(seq, seq[1:]):
            counts[a + b] = counts.get(a + b, 0) + 1
            totals[a] = totals.get(a, 0) + 1
    return {"counts": counts, "totals": totals, "v": len(lang["alphabet"]) + 1,
            "alphabet": set(lang["alphabet"]), "words": set(lang["words"])}


MODELS = {k: _model(v) for k, v in LANGS.items()}


def words_of(text: str):
    """Split into lowercase words of letters (from any supported alphabet)."""
    words, cur = [], []
    for ch in text.lower():
        if ch in LETTERS:
            cur.append(ch)
        elif cur:
            words.append("".join(cur)); cur = []
    if cur:
        words.append("".join(cur))
    return words


def score(text: str, lang: str) -> float:
    """Average per-letter plausibility of `text` in `lang` (higher is better)."""
    m = MODELS[lang]
    total, n = 0.0, 0
    for w in words_of(text):
        seq = "^" + w + "$"
        for a, b in zip(seq, seq[1:]):
            total += math.log((m["counts"].get(a + b, 0) + 1) / (m["totals"].get(a, 0) + m["v"]))
        total += sum(FOREIGN for ch in w if ch not in m["alphabet"])
        if w in m["words"]:
            total += WORD_BONUS * len(w)
        n += len(w)
    if n == 0:
        return -99.0
    return math.floor(total / n * 10000 + 0.5) / 10000


@dataclass
class Candidate:
    src: str
    dst: str
    text: str
    score: float

    @property
    def unchanged(self):
        return self.src == self.dst


def coverage(text: str, layout: str) -> float:
    letters = [ch for ch in text if ch.lower() in LETTERS]
    if not letters:
        return 0.0
    m = KEYMAPS[layout]
    return sum(ch in m for ch in letters) / len(letters)


def crack(text: str, min_coverage: float = 0.8):
    """Try every (typed-on, meant-for) layout pair and rank the distinct results.

    src == dst means "it was typed correctly". Pairs that produce identical text are merged,
    keeping the first in layout order (English, Russian, Kazakh, ...)."""
    out, seen = [], set()
    for src in ORDER:
        if coverage(text, src) < min_coverage:
            continue
        for dst in ORDER:
            t = text if dst == src else convert(text, src, dst)
            lang = LAYOUTS[dst]["lang"]
            if t == text:
                src_ = dst  # nothing changed: this is "as typed", in dst's language
            else:
                src_ = src
            if (t, lang) in seen:
                continue
            seen.add((t, lang))
            sc = score(t, lang) + PRIOR.get(lang, OTHER_PRIOR)
            out.append(Candidate(src_, dst, t, math.floor(sc * 10000 + 0.5) / 10000))
    out.sort(key=lambda c: -c.score)  # stable: ties keep layout order
    return out


def detect(text: str):
    """Best guess at what `text` was meant to say, or None if nothing applies.

    Returns the text unchanged (src == dst) unless a fix is clearly better."""
    res = crack(text)
    if not res:
        return None
    best = res[0]
    if best.unchanged:
        return best
    as_typed = [c for c in res if c.unchanged]
    if as_typed and best.score < as_typed[0].score + MARGIN:
        return as_typed[0]
    return best


def timed_crack(text: str):
    t0 = time.perf_counter()
    res = crack(text)
    pairs = sum(len(ORDER) for src in ORDER if coverage(text, src) >= 0.8)
    return res, pairs, (time.perf_counter() - t0) * 1000
