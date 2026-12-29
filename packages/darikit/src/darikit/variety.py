"""Lexical evidence for Dari or Iranian Persian, with abstention."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from darikit.errors import InvalidOptionError
from darikit.lexicon import Lexicon, Variety, default_lexicon
from darikit.tokenize import tokenize

Classification = Literal["prs", "pes", "mixed", "insufficient_evidence"]


@dataclass(frozen=True, slots=True)
class Evidence:
    text: str
    start: int
    end: int
    variety: Variety
    entry_id: str
    validation_status: str


@dataclass(frozen=True, slots=True)
class VarietyResult:
    classification: Classification
    evidence: tuple[Evidence, ...]
    model_version: str = "lexical-0.1.0"
    confidence: None = None
    """Always None: no labelled data exists to calibrate a probability."""


def detect_variety(
    text: str, *, min_markers: int = 2, lexicon: Lexicon | None = None
) -> VarietyResult:
    """Classify the wording of a text, never the person who wrote it.

    Abstains unless ``min_markers`` distinct marker words are found. Marker
    words from both varieties give ``mixed``.
    """
    if min_markers < 1:
        raise InvalidOptionError("min_markers must be at least 1")
    lexicon = lexicon or default_lexicon()
    tokens = tokenize(text)
    evidence = [
        Evidence(text[m.start : m.end], m.start, m.end, "prs", m.value.id,
                 m.value.validation_status.value)
        for m in lexicon.lemma_index.find(tokens)
        if m.value.marks_dari
    ] + [
        Evidence(text[m.start : m.end], m.start, m.end, "pes", m.value.id,
                 m.value.validation_status.value)
        for m in lexicon.iranian_marker_index.find(tokens)
    ]  # fmt: skip
    evidence.sort(key=lambda e: (e.start, e.variety))
    distinct = {(e.variety, e.entry_id) for e in evidence}
    varieties = {variety for variety, _ in distinct}
    result: Classification
    if len(distinct) < min_markers:
        result = "insufficient_evidence"
    elif len(varieties) == 2:
        result = "mixed"
    else:
        result = "prs" if "prs" in varieties else "pes"
    return VarietyResult(result, tuple(evidence))
