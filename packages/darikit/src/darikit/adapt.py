"""Vocabulary suggestions between varieties. Suggestions only, never rewrites."""

from __future__ import annotations

import re
from dataclasses import dataclass

from darikit.errors import InvalidOptionError
from darikit.lexicon import Lexicon, LexiconEntry, PhraseMatch, default_lexicon, match_key
from darikit.tokenize import tokenize

_QUOTED = re.compile(r"«[^»]*»|“[^”]*”|\"[^\"]*\"")


@dataclass(frozen=True, slots=True)
class Suggestion:
    original: str
    start: int
    end: int
    replacements: tuple[str, ...]
    reason: str
    warnings: tuple[str, ...]
    entry_ids: tuple[str, ...]
    confidence: None = None


def _is_marker(form: str, entry: LexiconEntry) -> bool:
    """Whether the form is recorded as characteristically Iranian Persian."""

    def key(text: str) -> str:
        return match_key(text).replace(" ", "")

    return key(form) in {key(m) for m in entry.iranian_markers}


def suggest_adaptations(
    text: str, target: str = "prs", preserve_meaning: bool = True, *, lexicon: Lexicon | None = None
) -> list[Suggestion]:
    """List words that might be replaced to suit the target variety.

    The text is not changed. Quoted passages are skipped, and Latin-script text
    never matches. With ``preserve_meaning`` (the default), words that map to
    more than one recorded sense are left out; pass False to see them, with a
    warning. Names are not detected, so check every suggestion in context.
    """
    if target not in ("prs", "pes"):
        raise InvalidOptionError(f"target must be 'prs' or 'pes', not {target!r}")
    lexicon = lexicon or default_lexicon()
    quoted = [m.span() for m in _QUOTED.finditer(text)]
    index = lexicon.equivalent_index if target == "prs" else lexicon.lemma_index
    grouped: dict[tuple[int, int], list[LexiconEntry]] = {}
    match: PhraseMatch[LexiconEntry]
    for match in index.find(tokenize(text)):
        if not any(s < match.end and match.start < e for s, e in quoted):
            grouped.setdefault((match.start, match.end), []).append(match.value)

    out = []
    for (start, end), entries in grouped.items():
        original = text[start:end]
        forms = [
            form
            for e in entries
            for form in ((e.lemma,) if target == "prs" else e.iranian_persian_equivalents)
        ]
        replacements = tuple(dict.fromkeys(forms))
        if not replacements or original in replacements:
            continue
        warnings = []
        if len(entries) > 1:
            if preserve_meaning:
                continue
            warnings.append(
                "The word has several recorded senses; the right one depends on context."
            )
        if target == "prs" and not all(_is_marker(original, e) for e in entries):
            warnings.append("The original is also used in Dari; a change may be unnecessary.")
        if any(e.notes for e in entries):
            warnings += [e.notes for e in entries if e.notes]
        if any(not e.reviewers for e in entries):
            warnings.append("Based on an entry no Dari speaker has reviewed.")
        glosses = "; ".join(e.english_glosses[0] for e in entries)
        out.append(
            Suggestion(
                original, start, end, replacements,
                f"Recorded {'Dari' if target == 'prs' else 'Iranian Persian'} term for: {glosses}",
                tuple(warnings), tuple(e.id for e in entries),
            )
        )  # fmt: skip
    return out
