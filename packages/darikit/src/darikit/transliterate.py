"""Candidate transliterations between Arabic-script and Romanized Dari.

Written Dari omits short vowels, and Latin spellings do not say which of
several letters with the same sound was meant. Every result is therefore a
list of candidates in heuristic order, never one certified answer.
"""

from __future__ import annotations

import heapq
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from typing import Literal

from darikit.errors import InvalidOptionError
from darikit.lexicon import Lexicon, default_lexicon
from darikit.normalize import ZWNJ, normalize
from darikit.tokenize import TokenKind, tokenize

Direction = Literal["to_latin", "to_dari"]
Method = Literal["lexicon", "rule", "unchanged"]

_LETTERS: dict[str, tuple[str, ...]] = {
    "آ": ("ā",), "ا": ("ā", "a"), "ب": ("b",), "پ": ("p",), "ت": ("t",), "ث": ("s",),
    "ج": ("j",), "چ": ("ch",), "ح": ("h",), "خ": ("kh",), "د": ("d",), "ذ": ("z",),
    "ر": ("r",), "ز": ("z",), "ژ": ("zh",), "س": ("s",), "ش": ("sh",), "ص": ("s",),
    "ض": ("z",), "ط": ("t",), "ظ": ("z",), "ع": ("ʿ",), "غ": ("gh",), "ف": ("f",),
    "ق": ("q",), "ک": ("k",), "گ": ("g",), "ل": ("l",), "م": ("m",), "ن": ("n",),
    "و": ("w", "ū", "ō"), "ه": ("h",), "ی": ("y", "ī", "ē"), "ئ": ("ʾ",), "ء": ("ʾ",),
    "أ": ("a",), "ؤ": ("ʾ",), "ة": ("a",), "ۀ": ("a-ye",),
}  # fmt: skip
_HARAKAT = {"َ": "a", "ِ": "e", "ُ": "o", "ً": "an", "ْ": "", "ّ": ""}

# Latin unit -> Arabic-script spellings, most common first. "" means unwritten.
_UNITS: dict[str, tuple[str, ...]] = {
    "kh": ("خ",), "gh": ("غ", "ق"), "sh": ("ش",), "ch": ("چ",), "zh": ("ژ",),
    "aa": ("ا",), "oo": ("و",), "ee": ("ی",), "ou": ("و",), "ai": ("ی",), "ay": ("ی",),
    "a": ("", "ا"), "b": ("ب",), "c": ("ک",), "d": ("د",), "e": ("", "ی"), "f": ("ف",),
    "g": ("گ",), "h": ("ه", "ح"), "i": ("ی", ""), "j": ("ج",), "k": ("ک",), "l": ("ل",),
    "m": ("م",), "n": ("ن",), "o": ("و", ""), "p": ("پ",), "q": ("ق",), "r": ("ر",),
    "s": ("س", "ص", "ث"), "t": ("ت", "ط"), "u": ("و", ""), "v": ("و",), "w": ("و",),
    "x": ("کس",), "y": ("ی",), "z": ("ز", "ذ", "ض", "ظ"),
}  # fmt: skip
_INITIAL = {
    "aa": ("آ",), "a": ("ا", "آ", "ع"), "e": ("ا", "ای"), "ee": ("ای",), "i": ("ای", "ا"),
    "o": ("ا", "او"), "oo": ("او",), "u": ("ا", "او"), "ou": ("او",), "ai": ("ای",), "ay": ("ای",),
}  # fmt: skip
_FINAL = {
    "a": ("ه", "ا"),
    "aa": ("ا",),
    "e": ("ه", "ی"),
    "ah": ("ه",),
    "i": ("ی",),
    "o": ("و",),
    "u": ("و",),
}
_UNIT = re.compile(r"kh|gh|sh|ch|zh|aa|oo|ee|ou|ai|ay|ah$|[a-z]")


@dataclass(frozen=True, slots=True)
class Candidate:
    text: str
    method: Method


@dataclass(frozen=True, slots=True)
class WordTransliteration:
    source: str
    start: int
    end: int
    candidates: tuple[Candidate, ...]
    truncated: bool = False
    """More spellings were possible than were returned."""

    @property
    def ambiguous(self) -> bool:
        """True unless the text passed through unchanged."""
        return any(c.method != "unchanged" for c in self.candidates)


@dataclass(frozen=True, slots=True)
class TransliterationResult:
    source: str
    direction: Direction
    text: str
    """The first candidate for each word. A reading aid, not a verified result."""
    words: tuple[WordTransliteration, ...]
    warnings: tuple[str, ...]

    @property
    def ambiguous(self) -> bool:
        return any(w.ambiguous for w in self.words)


@lru_cache(maxsize=16_384)
def phonetic_key(word: str) -> str:
    """Collapse common spelling variation in informal Romanized Dari."""
    folded = unicodedata.normalize("NFD", word.casefold())
    key = "".join(c for c in folded if c.isalpha() and not unicodedata.combining(c))
    for old, new in (("aa", "a"), ("ee", "i"), ("oo", "u"), ("ou", "u"), ("gh", "q"),
                     ("ay", "ai"), ("ey", "ai"), ("ei", "ai"), ("w", "v"), ("o", "u"), ("e", "i")):  # fmt: skip
        key = key.replace(old, new)
    key = re.sub(r"(.)\1+", r"\1", key)
    return re.sub(r"(?<=[ai])h$", "", key)


@lru_cache(maxsize=4)
def _romanized_index(lexicon: Lexicon) -> dict[str, tuple[str, ...]]:
    index: dict[str, list[str]] = {}
    for entry in lexicon.entries:
        for form in entry.romanizations:
            spellings = index.setdefault(phonetic_key(form), [])
            if entry.lemma not in spellings:
                spellings.append(entry.lemma)
    return {k: tuple(v) for k, v in index.items()}


def _combine(slots: list[tuple[str, ...]], limit: int) -> tuple[list[str], bool]:
    """Cheapest combinations first; the cost of an option is its position in its slot."""
    partial: list[tuple[int, str]] = [(0, "")]
    truncated = False
    beam = limit * 4
    for options in slots:
        grown = [(cost + i, head + o) for cost, head in partial for i, o in enumerate(options)]
        truncated = truncated or len(grown) > beam
        partial = heapq.nsmallest(beam, grown, key=lambda item: item[0])
    texts = list(dict.fromkeys(text for _, text in partial if text))
    return texts[:limit], truncated or len(texts) > limit


def _latin_slots(word: str) -> list[tuple[str, ...]]:
    slots: list[tuple[str, ...]] = []
    chars = normalize(word).replace(ZWNJ, "-")
    for i, char in enumerate(chars):
        if char in _HARAKAT:
            slots.append((_HARAKAT[char],))
        elif char == "ا" and i:
            slots.append(("ā",))
        elif char == "ا":
            slots.append(("a", "ā"))
        elif char in "وی" and i:
            # Between consonants a long vowel is likelier than a glide.
            glide, *vowels = _LETTERS[char]
            slots.append((*vowels, glide) if chars[i - 1] not in "اآ" else (glide, *vowels))
        elif char == "ه" and i and i == len(chars) - 1:
            slots.append(("a", "h"))
        else:
            slots.append(_LETTERS.get(char, (char,)))
    return slots


def _dari_slots(word: str) -> list[tuple[str, ...]]:
    folded = unicodedata.normalize("NFD", word.casefold().replace("ā", "aa"))
    ascii_word = "".join(c for c in folded if c.isascii() and c.isalpha())
    units = _UNIT.findall(ascii_word)
    slots = []
    for i, unit in enumerate(units):
        if i == 0 and unit in _INITIAL:
            slots.append(_INITIAL[unit])
        elif i == len(units) - 1 and unit in _FINAL:
            slots.append(_FINAL[unit])
        else:
            slots.append(_UNITS.get(unit, ("ه",)))
    return slots


def transliterate(
    text: str,
    direction: Direction | Literal["auto"] = "auto",
    *,
    max_candidates: int = 5,
    lexicon: Lexicon | None = None,
) -> TransliterationResult:
    """Return candidate transliterations for each word.

    ``auto`` picks the direction from the majority script. Candidates recorded
    in the lexicon come first; the rest are generated by rule. When converting
    to Dari, English words are not recognised and get candidates like any other.
    """
    if direction not in ("auto", "to_latin", "to_dari"):
        raise InvalidOptionError(f"unknown direction {direction!r}")
    if max_candidates < 1:
        raise InvalidOptionError("max_candidates must be at least 1")
    lexicon = lexicon or default_lexicon()
    tokens = tokenize(text)
    words = [t for t in tokens if t.kind is TokenKind.WORD]
    if direction == "auto":
        arabic = sum(not t.text[0].isascii() for t in words)
        direction = "to_latin" if arabic * 2 >= len(words) else "to_dari"

    results = []
    pieces = []
    cursor = 0
    for token in words:
        latin = unicodedata.name(token.text[0], "").startswith("LATIN")
        recorded: tuple[str, ...] = ()
        generated: list[str] = []
        truncated = False
        if direction == "to_latin" and not latin:
            recorded = tuple(
                r
                for m in lexicon.lookup(token.text)
                if m.match_type != "stem"  # would silently drop the ending
                for r in m.entry.romanizations
            )
            generated, truncated = _combine(_latin_slots(token.text), max_candidates)
        elif direction == "to_dari" and latin:
            recorded = _romanized_index(lexicon).get(phonetic_key(token.text), ())
            generated, truncated = _combine(_dari_slots(token.text), max_candidates)
        found = {r: Candidate(r, "lexicon") for r in recorded}
        for form in generated:
            found.setdefault(form, Candidate(form, "rule"))
        candidates = tuple(found.values()) or (Candidate(token.text, "unchanged"),)
        truncated = truncated or len(candidates) > max_candidates
        result = WordTransliteration(
            token.text, token.start, token.end, candidates[:max_candidates], truncated
        )
        results.append(result)
        pieces += [text[cursor : token.start], result.candidates[0].text]
        cursor = token.end
    pieces.append(text[cursor:])

    warnings = []
    methods = {w.candidates[0].method for w in results}
    if direction == "to_latin" and "rule" in methods:
        warnings.append("Rule-based candidates omit short vowels that the source does not write.")
    if direction == "to_dari" and methods - {"unchanged"}:
        warnings.append("Several Dari letters share a Latin spelling; check every candidate.")
    return TransliterationResult(text, direction, "".join(pieces), tuple(results), tuple(warnings))
