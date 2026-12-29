"""Tokenization and sentence segmentation with exact source offsets."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum
from typing import Literal

from darikit.errors import InvalidOptionError
from darikit.normalize import ZWNJ


class TokenKind(StrEnum):
    WORD = "word"
    NUMBER = "number"
    URL = "url"
    EMAIL = "email"
    PUNCT = "punct"
    OTHER = "other"


@dataclass(frozen=True, slots=True)
class Token:
    """``source[start:end] == text`` always holds."""

    text: str
    start: int
    end: int
    kind: TokenKind


@dataclass(frozen=True, slots=True)
class Sentence:
    text: str
    start: int
    end: int


_DIGIT = "0-9\u0660-\u0669\u06f0-\u06f9"
_ARABIC = (
    "\u0610-\u061a\u0620-\u065f\u066e-\u06d3\u06d5-\u06dc\u06df-\u06e8\u06ea-\u06ef"
    "\u06fa-\u06ff\u0750-\u077f\u0870-\u088e\u0890-\u08ff\ufb50-\ufdcf\ufdf0-\ufdfb\ufe70-\ufefc"
)
_ARABIC_WORD = rf"[{_ARABIC}]+(?:[\u200c\u200d]+[{_ARABIC}]+)*"
# Any other alphabetic run: Latin, Cyrillic and so on, with inner ' or -.
_OTHER_LETTER = rf"[^\W\d_{_ARABIC}][\u0300-\u036f]*"
_OTHER_WORD = rf"(?:{_OTHER_LETTER})+(?:['’\-](?:{_OTHER_LETTER})+)*"
_PATTERN = re.compile(
    rf"""
    (?P<url>(?:https?://|www\.)[^\s<>"«»،؛؟]*[^\s<>"«»،؛؟.,;:!?)\]}}'])
  | (?P<email>[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+)
  | (?P<number>[{_DIGIT}]+(?:[.,:/٫٬][{_DIGIT}]+)*)
  | (?P<word>{_ARABIC_WORD}|{_OTHER_WORD})
  | (?P<punct>\.{{2,}}|[!-/:-@\[-`{{-~«»،؛؟۔…–—‘’“”٪٫٬٭])
  | (?P<other>\S)
    """,
    re.VERBOSE,
)
_SENTENCE_END = re.compile(r"[.!?؟۔…]+[»”\"')\]]*(?=\s|$)|\n+")


def tokenize(text: str, *, compounds: Literal["keep", "split"] = "keep") -> list[Token]:
    """Split text into tokens without altering a character of it.

    With ``compounds="split"``, words containing a zero-width non-joiner
    (``می‌روم``) become one token per part.
    """
    if compounds not in ("keep", "split"):
        raise InvalidOptionError(f"compounds must be 'keep' or 'split', not {compounds!r}")
    tokens: list[Token] = []
    for match in _PATTERN.finditer(text):
        kind = TokenKind(match.lastgroup or "other")
        if compounds == "split" and kind is TokenKind.WORD and ZWNJ in match.group():
            tokens += [
                Token(p.group(), match.start() + p.start(), match.start() + p.end(), kind)
                for p in re.finditer(rf"[^{ZWNJ}]+", match.group())
            ]
        else:
            tokens.append(Token(match.group(), match.start(), match.end(), kind))
    return tokens


def sentences(text: str) -> list[Sentence]:
    """Split on sentence-final punctuation and line breaks.

    There is no abbreviation list: ``Dr. Ahmad`` is split after ``Dr.``.
    """
    out: list[Sentence] = []

    def add(start: int, end: int) -> None:
        chunk = text[start:end]
        stripped = chunk.strip()
        if stripped:
            begin = start + len(chunk) - len(chunk.lstrip())
            out.append(Sentence(stripped, begin, begin + len(stripped)))

    cursor = 0
    for match in _SENTENCE_END.finditer(text):
        add(cursor, match.end())
        cursor = match.end()
    add(cursor, len(text))
    return out
