"""Explanations of recorded expressions and vocabulary found in a text."""

from __future__ import annotations

from dataclasses import dataclass

from darikit.lexicon import Expression, Lexicon, LexiconEntry, default_lexicon
from darikit.tokenize import tokenize


@dataclass(frozen=True, slots=True)
class Explanation:
    text: str
    expressions: tuple[Expression, ...]
    terms: tuple[LexiconEntry, ...]

    @property
    def found(self) -> bool:
        return bool(self.expressions or self.terms)


def explain(text: str, *, lexicon: Lexicon | None = None) -> Explanation:
    """Look up what is recorded about a text. An empty result means "not recorded"."""
    lexicon = lexicon or default_lexicon()
    tokens = tokenize(text)
    expressions = {m.value.id: m.value for m in lexicon.expression_index.find(tokens)}
    terms = {m.value.id: m.value for m in lexicon.lemma_index.find(tokens)}
    return Explanation(text, tuple(expressions.values()), tuple(terms.values()))
