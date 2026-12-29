"""Lexical retrieval of vocabulary notes for use in an LLM prompt."""

from __future__ import annotations

import re
from dataclasses import dataclass

from darikit.errors import InvalidOptionError
from darikit.lexicon import Expression, Lexicon, LexiconEntry, default_lexicon
from darikit.tokenize import TokenKind, tokenize
from darikit.transliterate import phonetic_key

# Two of these mean the query is English, where Romanized look-ups would misfire
# ("but" sounds like the Dari word for shoe).
_ENGLISH = frozenset({
    "the", "of", "and", "what", "with", "how", "which", "are", "for", "this", "that", "from",
    "can", "does",
})  # fmt: skip


@dataclass(frozen=True, slots=True)
class ContextResult:
    text: str
    """Prompt-ready notes; empty when nothing matched."""
    terms: tuple[LexiconEntry, ...]
    expressions: tuple[Expression, ...] = ()


def _line(entry: LexiconEntry) -> str:
    line = f"- {entry.lemma}: {', '.join(entry.english_glosses)}"
    if entry.iranian_persian_equivalents:
        line += f" (Iranian Persian: {'، '.join(entry.iranian_persian_equivalents)})"
    return line


def build_context(
    user_query: str,
    target_language: str = "prs",
    max_terms: int = 10,
    *,
    lexicon: Lexicon | None = None,
) -> ContextResult:
    """Collect Dari vocabulary relevant to a query in any supported language.

    Matches Dari words, Iranian Persian equivalents, Romanized spellings and
    whole English glosses, in order of appearance. No embeddings are involved.
    """
    if target_language != "prs":
        raise InvalidOptionError("only target_language='prs' is supported")
    if max_terms < 1:
        raise InvalidOptionError("max_terms must be at least 1")
    lexicon = lexicon or default_lexicon()
    tokens = tokenize(user_query)
    hits = [(m.start, m.value) for m in lexicon.lemma_index.find(tokens)]
    hits += [(m.start, m.value) for m in lexicon.equivalent_index.find(tokens)]
    is_english = len(_ENGLISH & {t.text.casefold() for t in tokens}) >= 2
    latin = {
        phonetic_key(t.text): t.start
        for t in reversed(tokens)
        if not is_english and t.kind is TokenKind.WORD and t.text.isascii() and len(t.text) > 2
    }
    lowered = user_query.casefold()
    for entry in lexicon.entries:
        for gloss in entry.english_glosses:
            if found := re.search(rf"\b{re.escape(gloss.casefold())}s?\b", lowered):
                hits.append((found.start(), entry))
        for form in entry.romanizations:
            if (position := latin.get(phonetic_key(form))) is not None:
                hits.append((position, entry))
    hits.sort(key=lambda hit: hit[0])
    terms = tuple({e.id: e for _, e in hits}.values())[:max_terms]
    expressions = tuple(
        {m.value.id: m.value for m in lexicon.expression_index.find(tokens)}.values()
    )
    if not terms and not expressions:
        return ContextResult("", ())
    lines = ["Afghan Dari vocabulary notes:"] + [_line(e) for e in terms]
    lines += [f"- {x.expression}: {x.intended_meaning}" for x in expressions]
    return ContextResult("\n".join(lines), terms, expressions)
