"""Offset-preserving Unicode normalization for Dari text.

Every output character remembers the span of the original string it came from,
so annotations made on normalized text can be projected back onto the source.
"""

from __future__ import annotations

import unicodedata
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal, overload

from darikit.errors import InvalidOptionError

Mode = Literal["conservative", "aggressive"]

ZWNJ = "\u200c"
_KAF = {"ك": "ک"}
_YEH = {"ي": "ی"}
_ALEF_MAKSURA = {"ى": "ی"}
_INVISIBLE = frozenset("\ufeff\u200b\u00ad\u2060")
_BIDI = frozenset("\u061c\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")
_TATWEEL = "ـ"
# Vowel signs, tanwin, shadda, sukun and superscript alef. Madda and hamza
# (U+0653-0655) are left alone: they distinguish letters.
_HARAKAT = frozenset(chr(c) for c in range(0x064B, 0x0653)) | {"\u0670"}
_DIGITS = {chr(base + i): str(i) for base in (0x0660, 0x06F0) for i in range(10)}
_PUNCT = {"?": "؟", ",": "،", ";": "؛"}


@dataclass(frozen=True, slots=True)
class Transformation:
    """How often one rule changed the text.

    ``reversible`` is true only when the change is a Unicode canonical equivalence.
    """

    rule: str
    count: int
    reversible: bool
    description: str


@dataclass(frozen=True, slots=True)
class NormalizationResult:
    text: str
    original: str
    mode: Mode
    transformations: tuple[Transformation, ...]
    spans: tuple[tuple[int, int], ...]
    """``spans[i]`` is the original (start, end) that produced ``text[i]``."""

    def original_span(self, start: int, end: int) -> tuple[int, int]:
        """Map a non-empty slice of the normalized text to the original."""
        if not 0 <= start < end <= len(self.text):
            raise InvalidOptionError(f"invalid span ({start}, {end}) for length {len(self.text)}")
        covered = self.spans[start:end]
        return min(s for s, _ in covered), max(e for _, e in covered)


_Char = tuple[str, int, int]
_Buffer = list[_Char]
_Step = Callable[[_Buffer], tuple[_Buffer, int]]


def _is_arabic_letter(char: str) -> bool:
    return unicodedata.category(char) == "Lo" and unicodedata.name(char, "").startswith("ARABIC")


def _replace(table: dict[str, str]) -> _Step:
    def step(buf: _Buffer) -> tuple[_Buffer, int]:
        out = [(table.get(c, c), s, e) for c, s, e in buf]
        return out, sum(c in table for c, _, _ in buf)

    return step


def _remove(chars: frozenset[str]) -> _Step:
    def step(buf: _Buffer) -> tuple[_Buffer, int]:
        out = [item for item in buf if item[0] not in chars]
        return out, len(buf) - len(out)

    return step


def _emit(text: str, group: _Buffer) -> _Buffer:
    start, end = min(s for _, s, _ in group), max(e for _, _, e in group)
    return [(c, start, end) for c in text]


def _nfc(buf: _Buffer) -> tuple[_Buffer, int]:
    out: _Buffer = []
    count = i = 0
    while i < len(buf):
        j = i + 1
        while j < len(buf) and unicodedata.combining(buf[j][0]):
            j += 1
        group = buf[i:j]
        before = "".join(c for c, _, _ in group)
        after = unicodedata.normalize("NFC", before)
        if after == before:
            out += group
        else:
            out += _emit(after, group)
            count += 1
        i = j
    return out, count


def _presentation_forms(buf: _Buffer) -> tuple[_Buffer, int]:
    """Expand positional glyph codes (ﻻ, ﮐ) left by old fonts and PDF extraction.

    U+FDF0-FDFF are whole-word ligatures such as the rial sign; expanding those
    would change vocabulary, so they are not touched.
    """
    out: _Buffer = []
    count = 0
    for item in buf:
        code = ord(item[0])
        if 0xFB50 <= code < 0xFDF0 or 0xFE70 <= code <= 0xFEFC:
            expanded = unicodedata.normalize("NFKC", item[0])
            # Isolated vowel signs expand to space + mark; that is not a letter form.
            if expanded != item[0] and " " not in expanded:
                out += _emit(expanded, [item])
                count += 1
                continue
        out.append(item)
    return out, count


def _is_horizontal_space(char: str) -> bool:
    return char == "\t" or unicodedata.category(char) == "Zs"


def _whitespace(buf: _Buffer) -> tuple[_Buffer, int]:
    out: _Buffer = []
    count = i = 0
    while i < len(buf):
        if not _is_horizontal_space(buf[i][0]):
            out.append(buf[i])
            i += 1
            continue
        j = i
        while j < len(buf) and _is_horizontal_space(buf[j][0]):
            j += 1
        if i == 0 or j == len(buf):
            count += 1
        else:
            out += _emit(" ", buf[i:j])
            count += j - i > 1 or buf[i][0] != " "
        i = j
    return out, count


def _zwnj(buf: _Buffer) -> tuple[_Buffer, int]:
    """Keep a joiner only where it can separate two letters."""

    def joins(char: str) -> bool:
        return unicodedata.category(char)[0] in "LMN"

    out: _Buffer = []
    for i, item in enumerate(buf):
        if item[0] == ZWNJ:
            following = buf[i + 1][0] if i + 1 < len(buf) else " "
            if not out or not joins(out[-1][0]) or not joins(following):
                continue
        out.append(item)
    return out, len(buf) - len(out)


def _punctuation(buf: _Buffer) -> tuple[_Buffer, int]:
    out: _Buffer = []
    count = 0
    for char, start, end in buf:
        if char in _PUNCT and out and _is_arabic_letter(out[-1][0]):
            char = _PUNCT[char]
            count += 1
        out.append((char, start, end))
    return out, count


def _elongation(buf: _Buffer) -> tuple[_Buffer, int]:
    out: _Buffer = []
    count = i = 0
    while i < len(buf):
        j = i + 1
        while j < len(buf) and buf[j][0] == buf[i][0]:
            j += 1
        if j - i >= 3 and _is_arabic_letter(buf[i][0]):
            out += _emit(buf[i][0], buf[i:j])
            count += 1
        else:
            out += buf[i:j]
        i = j
    return out, count


@dataclass(frozen=True, slots=True)
class _Rule:
    name: str
    step: _Step
    reversible: bool
    description: str


# "Reversible" means no distinction is lost: the output is canonically equivalent
# Unicode. Every other rule discards something, so results keep `original` and `spans`.
_CONSERVATIVE = (
    _Rule("unicode_nfc", _nfc, True, "Compose canonically equivalent sequences (NFC)."),
    _Rule("presentation_forms", _presentation_forms, False, "Expand positional glyph codes."),
    _Rule("invisible_characters", _remove(_INVISIBLE), False, "Remove BOM, ZWSP, soft hyphen."),
    _Rule("tatweel", _remove(frozenset(_TATWEEL)), False, "Remove typographic stretching (ـ)."),
    _Rule("arabic_kaf", _replace(_KAF), False, "Arabic kaf ك to ک."),
    _Rule("arabic_yeh", _replace(_YEH), False, "Arabic yeh ي to ی."),
    _Rule("whitespace", _whitespace, False, "Collapse and trim horizontal whitespace."),
    _Rule("zwnj", _zwnj, False, "Drop zero-width non-joiners that separate nothing."),
)
_AGGRESSIVE = (
    _Rule("bidi_controls", _remove(_BIDI), False, "Remove text-direction controls."),
    _Rule("alef_maksura", _replace(_ALEF_MAKSURA), False, "Alef maksura ى to ی."),
    _Rule("diacritics", _remove(_HARAKAT), False, "Remove vowel signs, shadda and tanwin."),
    _Rule("digits", _replace(_DIGITS), False, "Arabic and Persian digits to 0-9."),
    _Rule("punctuation", _punctuation, False, "? , ; after an Arabic letter to ؟ ، ؛."),
    _Rule("elongation", _elongation, False, "Collapse a letter repeated three or more times."),
)
_MAX_PASSES = 20


@overload
def normalize(text: str, mode: Mode = ..., return_metadata: Literal[False] = ...) -> str: ...
@overload
def normalize(
    text: str, mode: Mode = ..., *, return_metadata: Literal[True]
) -> NormalizationResult: ...
@overload
def normalize(text: str, mode: Mode, return_metadata: Literal[True]) -> NormalizationResult: ...


def normalize(
    text: str, mode: Mode = "conservative", return_metadata: bool = False
) -> str | NormalizationResult:
    """Normalize encoding variation without replacing vocabulary.

    ``conservative`` repairs encoding artefacts only. ``aggressive`` also drops
    vowel signs, unifies digits and collapses elongation; use it for matching,
    not for text you will show to someone. Pashto letters are never changed.
    """
    if mode not in ("conservative", "aggressive"):
        raise InvalidOptionError(f"mode must be 'conservative' or 'aggressive', not {mode!r}")
    rules = _CONSERVATIVE if mode == "conservative" else _CONSERVATIVE + _AGGRESSIVE
    buf: _Buffer = [(c, i, i + 1) for i, c in enumerate(text)]
    counts: Counter[str] = Counter()
    # One rule can expose work for an earlier one (removing a mark leaves two
    # spaces adjacent), so run to a fixed point. That also gives idempotence.
    for _ in range(_MAX_PASSES):
        changed = False
        for rule in rules:
            buf, count = rule.step(buf)
            counts[rule.name] += count
            changed = changed or count > 0
        if not changed:
            break
    result = "".join(c for c, _, _ in buf)
    if not return_metadata:
        return result
    return NormalizationResult(
        text=result,
        original=text,
        mode=mode,
        transformations=tuple(
            Transformation(r.name, counts[r.name], r.reversible, r.description)
            for r in rules
            if counts[r.name]
        ),
        spans=tuple((s, e) for _, s, e in buf),
    )
